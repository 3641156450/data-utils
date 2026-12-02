# -*- coding: utf-8 -*-
"""
harvest_siteC.py — SiteC Maps xx POI dataxxxthe regionxphonexx(source 3)

xx:
  - SiteC Maps Foundation xxdata(Meta/Bing/TomTom xx), S3 xxxxxx
  - duckdb xxx bbox xx, xxxxxxx; the regionxx COPY xxxx parquet
  - x release xx: xx release xxxx(dataxxxxx), x release xxxxxx
  - phonexxx + xxxxxxxsourcexxx(QA xx)

xx:
  python harvest_siteC.py              # xx release xxxxx, xxxxxx
  python harvest_siteC.py --force      # xx release xxxxxx
  python harvest_siteC.py --release 2026-11-18.0   # xxxx

xx: data/siteC_records.jsonl  xx: {key, name, phone, email, lat, lon, otv_cat}
xxx: 0=xx(xxxxxx) | 1=xxxx
"""
import argparse
import datetime
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
JSONL = os.path.join(DATA, 'siteC_records.jsonl')
LOCAL_PARQUET = os.path.join(DATA, 'siteC_hk.parquet')
STATE = os.path.join(DATA, 'state_siteC.json')
RELEASE = '2026-11-18.0'
S3_URL = f's3://siteCmaps-us-west-2/release/{RELEASE}/theme=places/type=place/*.parquet'
BBOX = (113.82, 22.15, 114.44, 22.56)   # xmin, ymin, xmax, ymax

CHAIN_BRANDS = re.compile(
    r'(?i)(7-Eleven|Seven[- ]?Eleven|Circle ?K|OKxxx|McDonald|xxx|xxx|'
    r'KFC|xxx|Pizza ?Hut|xxx|xxx|Starbucks|xxx|Subway|xxx|'
    r'Wellcome|xx|Parkn|xx|Market Place|fusion|U ?Select|'
    r'Costa|Pacific ?Coffee|Delifrance|Fairwood|xxx|Café ?de ?Coral|'
    r'xxx|xxx|Maxim|xx|Burger ?King|xxx|DHL|FedEx|UPS|xx|'
    r'HSBC|xx|xx|Hang ?Seng|xx|Bank ?of ?China|xxbank|xxbank|'
    r'xx|Standard ?Chartered|Citi|xx|xxbank|xxbank|'
    r'Wing ?Lung|xx|Dah ?Sing|xx|ICBC|xxbank|xxbank|7-?11)')

CAT_MAP = [
    (re.compile(r'construction|engineer|electrical|plumb|renovat|contractor|builder', re.I), 'xxxx'),
    (re.compile(r'repair|craft|car_repair|metal|wood|handicraft|joiner|painter|manufactur|factory', re.I), 'mfgxx'),
    (re.compile(r'wholesale|trade|export|import', re.I), 'xx'),
    (re.compile(r'freight|logistics|courier|forward|moving|transport|shipping', re.I), 'xxxx'),
    (re.compile(r'print|packag', re.I), 'xxxx'),
    (re.compile(r'electronic|electric|hvac|machin|hardware|doityourself', re.I), 'xxxx'),
    (re.compile(r'food|grocery|bakery|butcher|greengrocer|seafood|restaurant|fast_food|cafe|bar', re.I), 'xxxx'),
    (re.compile(r'clothes|garment|textile|fashion|tailor|fabric', re.I), 'xxxx'),
    (re.compile(r'jewelry|jewellery|gold', re.I), 'xxxx'),
    (re.compile(r'account|audit|consult|lawyer|marketing|design|advertis|software|computer|it_services', re.I), 'xxxx'),
    (re.compile(r'beauty|hair|spa|nail|massage', re.I), 'xxxx'),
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
    """SiteC phone(x +85223456789 / +852 2345 6789 / xx 8 x) → '+852 XXXX XXXX'"""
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
    return 'xxxx'


def download_subset(release):
    """duckdb xx bbox xx → the regionxphonexxxxxx parquet"""
    import duckdb
    xmin, ymin, xmax, ymax = BBOX
    s3_url = f's3://siteCmaps-us-west-2/release/{release}/theme=places/type=place/*.parquet'
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs;")
    con.execute("PRAGMA threads=16; SET s3_region='us-west-2';")
    con.execute("SET s3_access_key_id=''; SET s3_secret_access_key=''; SET s3_session_token='';")
    con.execute("SET http_timeout=1200000; SET http_retries=5; SET http_retry_wait_ms=2000;")
    tmp = LOCAL_PARQUET + '.tmp'
    t0 = datetime.datetime.now()
    print(f'[xx] bbox xx + xphonexx → {tmp} (xxxxxxxx, xx 20-60 xx)', flush=True)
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
    print(f'[xx] {n} x (xx {(datetime.datetime.now() - t0).seconds // 60} xx) -> {LOCAL_PARQUET}', flush=True)
    return n


def jsonl_convert():
    """xx parquet → siteC_records.jsonl (xxxxxx, xxx state seen)"""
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
    print(f'[xx] xx {n_new} x -> {JSONL}', flush=True)
    return 0


def main():
    ap = argparse.ArgumentParser(description='SiteC Maps the region POI xx')
    ap.add_argument('--force', action='store_true', help='xx release xxxxxx')
    ap.add_argument('--release', default=RELEASE, help='SiteC release xx')
    args = ap.parse_args()
    release = args.release

    os.makedirs(DATA, exist_ok=True)
    st = load_state()
    if not args.force and st.get('release') == release and os.path.exists(JSONL):
        print(f'[xx] release {release} xxx ({st.get("converted_at", "?")}), xxxxx --force')
        return 0
    try:
        download_subset(release)
        return jsonl_convert()
    except Exception as e:
        import traceback
        print(f'[xx] {type(e).__name__}: {e}', flush=True)
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())
