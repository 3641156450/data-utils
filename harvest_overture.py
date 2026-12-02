# -*- coding: utf-8 -*-
"""
harvest_overture.py — Overture Maps 开放 POI 数据集采集香港带电话商户(源 3)

特点:
  - Overture Maps Foundation 开放数据(Meta/Bing/TomTom 聚合), S3 公开桶零反爬
  - duckdb 远程按 bbox 裁剪, 只下载命中行组; 香港子集 COPY 落地本地 parquet
  - 按 release 断点: 同一 release 只采一次(数据是月度快照), 新 release 出现自动重扫
  - 电话标准化 + 品牌连锁黑名单源头剔除(HR 禁项)

用法:
  python harvest_overture.py              # 当前 release 未采过才采, 采过直接返回
  python harvest_overture.py --force      # 忽略 release 断点强制重采
  python harvest_overture.py --release 2026-11-18.0   # 指定版本

输出: data/overture_records.jsonl  每行: {key, name, phone, email, lat, lon, otv_cat}
退出码: 0=成功(含已采过跳过) | 1=内部异常
"""
import argparse
import datetime
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
JSONL = os.path.join(DATA, 'overture_records.jsonl')
LOCAL_PARQUET = os.path.join(DATA, 'overture_hk.parquet')
STATE = os.path.join(DATA, 'state_overture.json')
RELEASE = '2026-11-18.0'
S3_URL = f's3://overturemaps-us-west-2/release/{RELEASE}/theme=places/type=place/*.parquet'
BBOX = (113.82, 22.15, 114.44, 22.56)   # xmin, ymin, xmax, ymax

CHAIN_BRANDS = re.compile(
    r'(?i)(7-Eleven|Seven[- ]?Eleven|Circle ?K|OK便利店|McDonald|麥當勞|麦当劳|'
    r'KFC|肯德基|Pizza ?Hut|必勝客|必胜客|Starbucks|星巴克|Subway|賽百味|'
    r'Wellcome|惠康|Parkn|百佳|Market Place|fusion|U ?Select|'
    r'Costa|Pacific ?Coffee|Delifrance|Fairwood|大快活|Café ?de ?Coral|'
    r'大家樂|大家乐|Maxim|美心|Burger ?King|漢堡王|DHL|FedEx|UPS|順豐|'
    r'HSBC|匯豐|汇丰|Hang ?Seng|恒生|Bank ?of ?China|中國銀行|中国银行|'
    r'渣打|Standard ?Chartered|Citi|花旗|東亞銀行|东亚银行|'
    r'Wing ?Lung|永隆|Dah ?Sing|大新|ICBC|工商銀行|工商银行|7-?11)')

CAT_MAP = [
    (re.compile(r'construction|engineer|electrical|plumb|renovat|contractor|builder', re.I), '建筑工程'),
    (re.compile(r'repair|craft|car_repair|metal|wood|handicraft|joiner|painter|manufactur|factory', re.I), '制造维修'),
    (re.compile(r'wholesale|trade|export|import', re.I), '贸易'),
    (re.compile(r'freight|logistics|courier|forward|moving|transport|shipping', re.I), '物流运输'),
    (re.compile(r'print|packag', re.I), '印刷包装'),
    (re.compile(r'electronic|electric|hvac|machin|hardware|doityourself', re.I), '电子机电'),
    (re.compile(r'food|grocery|bakery|butcher|greengrocer|seafood|restaurant|fast_food|cafe|bar', re.I), '餐饮食品'),
    (re.compile(r'clothes|garment|textile|fashion|tailor|fabric', re.I), '服装纺织'),
    (re.compile(r'jewelry|jewellery|gold', re.I), '珠宝首饰'),
    (re.compile(r'account|audit|consult|lawyer|marketing|design|advertis|software|computer|it_services', re.I), '专业服务'),
    (re.compile(r'beauty|hair|spa|nail|massage', re.I), '美容美发'),
]


def load_state():
    if os.path.exists(STATE):
        try:
            with open(STATE, encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_state(st):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, STATE)


def std_phone(raw):
    """Overture 电话(如 +85223456789 / +852 2345 6789 / 本地 8 位) → '+852 XXXX XXXX'"""
    for part in re.split(r'[,;/、]', str(raw or '')):
        d = re.sub(r'\D', '', part)
        if len(d) == 8 and d[0] in '23569':
            return f'+852 {d[:4]} {d[4:]}'
        if len(d) == 11 and d.startswith('852') and d[3] in '23569':
            return f'+852 {d[3:7]} {d[7:]}'
        if len(d) == 12 and d.startswith('00852') and d[5] in '23569':
            return f'+852 {d[5:9]} {d[9:]}'
    return ''


def map_cat(cat):
    for pat, c in CAT_MAP:
        if pat.search(str(cat or '')):
            return c
    return '商贸服务'


def download_subset(release):
    """duckdb 远程 bbox 裁剪 → 香港带电话子集落地本地 parquet"""
    import duckdb
    xmin, ymin, xmax, ymax = BBOX
    s3_url = f's3://overturemaps-us-west-2/release/{release}/theme=places/type=place/*.parquet'
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    con.execute("PRAGMA threads=16; SET s3_region='us-west-2';")
    con.execute("SET s3_access_key_id=''; SET s3_secret_access_key=''; SET s3_session_token='';")
    con.execute("SET http_timeout=1200000; SET http_retries=5; SET http_retry_wait_ms=2000;")
    tmp = LOCAL_PARQUET + '.tmp'
    t0 = datetime.datetime.now()
    print(f'[下载] bbox 过滤 + 带电话过滤 → {tmp} (远程只拉命中行组, 预计 20-60 分钟)', flush=True)
    con.execute(f"""
        COPY (
            SELECT id,
                   names."primary" AS name,
                   phones,
                   emails,
                   websites,
                   basic_category,
                   taxonomy."primary" AS cat_primary,
                   confidence
            FROM read_parquet('{s3_url}')
            WHERE bbox.xmin >= {xmin} AND bbox.xmax <= {xmax}
              AND bbox.ymin >= {ymin} AND bbox.ymax <= {ymax}
              AND len(phones) > 0
              AND (operating_status IS NULL OR operating_status != 'permanently_closed')
        ) TO '{tmp}' (FORMAT PARQUET, COMPRESSION ZSTD)
    """)
    os.replace(tmp, LOCAL_PARQUET)
    n = con.execute(f"SELECT count(*) FROM read_parquet('{LOCAL_PARQUET}')").fetchone()[0]
    print(f'[完成] {n} 条 (耗时 {(datetime.datetime.now() - t0).seconds // 60} 分钟) -> {LOCAL_PARQUET}', flush=True)
    return n


def jsonl_convert():
    """本地 parquet → overture_records.jsonl (逐行原子追加, 幂等靠 state seen)"""
    import duckdb
    con = duckdb.connect()
    rows = con.execute(
        f"SELECT id, name, phones, emails, websites, basic_category, cat_primary, confidence "
        f"FROM read_parquet('{LOCAL_PARQUET}')").fetchall()
    st = load_state()
    seen = set(st.get('seen_keys', []))
    n_new = 0
    with open(JSONL, 'a', encoding='utf-8') as fh:
        for (pid, name, phones, emails, websites, bcat, cprim, conf) in rows:
            k = f'OTV/{pid}'
            if k in seen:
                continue
            seen.add(k)
            name = (name or '').strip()
            phone = ''
            for p in (phones or []):
                phone = std_phone(p)
                if phone:
                    break
            email = ''
            for e in (emails or []):
                e = str(e).strip().lower()
                if re.match(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$', e):
                    email = e
                    break
            if not name or not phone:
                continue
            if CHAIN_BRANDS.search(name):
                continue
            rec = {'key': k, 'name': name, 'phone': phone, 'email': email,
                   'website': (websites or [''])[0] if websites else '',
                   'otv_cat': map_cat(bcat or cprim), 'confidence': conf}
            fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
            n_new += 1
    st['seen_keys'] = list(seen)[-500000:]
    st['release'] = RELEASE
    st['converted_at'] = datetime.date.today().isoformat()
    save_state(st)
    print(f'[转换] 新增 {n_new} 条 -> {JSONL}', flush=True)
    return 0


def main():
    ap = argparse.ArgumentParser(description='Overture Maps 香港 POI 采集')
    ap.add_argument('--force', action='store_true', help='忽略 release 断点强制重采')
    ap.add_argument('--release', default=RELEASE, help='Overture release 版本')
    args = ap.parse_args()
    release = args.release

    os.makedirs(DATA, exist_ok=True)
    st = load_state()
    if not args.force and st.get('release') == release and os.path.exists(JSONL):
        print(f'[跳过] release {release} 已采过 ({st.get("converted_at", "?")}), 如需重采用 --force')
        return 0
    try:
        download_subset(release)
        return jsonl_convert()
    except Exception as e:
        import traceback
        print(f'[异常] {type(e).__name__}: {e}', flush=True)
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
