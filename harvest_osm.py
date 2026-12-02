# -*- coding: utf-8 -*-
"""
harvest_osm.py — OpenStreetMap Overpass 采集香港带联系方式的 POI（源 2）

特点:
  - 直连零反爬, 免费开放数据接口
  - HK bbox 切成网格逐格查询, state 断点续采
  - 每晚重扫全部网格也能吃到新增/更新的 POI (增长式)
  - 多端点自动切换 + 重试退避 + 限速
  - 只留 name + (电话或邮箱) 的条目, 品牌连锁黑名单(HR 禁项)在源头剔除

用法:
  python harvest_osm.py                    # 全网格扫描(断点续采)
  python harvest_osm.py --max-cells 10     # 本次最多扫 10 格(测试/限流)
  python harvest_osm.py --refresh          # 忽略断点, 全部重扫
  python harvest_osm.py --workers 1        # 串行(默认就是串行, 遵守 Overpass 限速)

输出: data/osm_records.jsonl  每行: {key, name, phone, email, lat, lon, osm_cat}
退出码: 0=成功 | 1=内部异常
"""
import argparse
import datetime
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
JSONL = os.path.join(DATA, 'osm_records.jsonl')
STATE = os.path.join(DATA, 'state_osm.json')
UA = 'hk-contact-research/1.0 (contact list building; one-off daily)'
ENDPOINTS = [
    'https://overpass-api.de/api/interpreter',
    'https://overpass.kumi.systems/api/interpreter',
]
# HK 全域 bbox
BBOX = (22.15, 113.82, 22.56, 114.44)
CELL = 0.055           # 网格步长(度), 约 6km
CELL_SLEEP = 3.0       # 每格查询间隔(限速礼貌)
RETRY = 4
TIMEOUT = 150

# 品牌连锁黑名单(HR 禁项: 连锁店; OSM shop 标签里大量连锁)
CHAIN_BRANDS = re.compile(
    r'(?i)(7-Eleven|Seven[- ]?Eleven|Circle ?K|OK便利店|McDonald|麥當勞|麦当劳|'
    r'KFC|肯德基|Pizza ?Hut|必勝客|必胜客|Starbucks|星巴克|Subway|賽百味|'
    r'Wellcome|惠康|Parkn|百佳|PNSM|Market Place|fusion|惠康超級|U ?Select|'
    r'Costa|Pacific ?Coffee|Arome|Delifrance|Fairwood|大快活|Café ?de ?Coral|'
    r'大家樂|大家乐|Maxim|美心|KFC|Burger ?King|漢堡王|DHL|FedEx|UPS|順豐|'
    r'HSBC|匯豐|汇丰|Hang ?Seng|恒生|Bank ?of ?China|中國銀行|中国银行|'
    r'渣打|Standard ?Chartered|Citi|花旗|Hang ?Seng|東亞銀行|东亚银行|'
    r'Wing ?Lung|永隆|永隆銀行|Dah ?Sing|大新|CMB|ICBC|工商銀行|工商银行|'
    r'7-?11|Kam ?Kee|龍堡|Bombay ?Poké|Triple ?O|Oliver.?s ?Super ?Sandwich)')

# OSM 标签 -> 类别
CAT_MAP = [
    (re.compile(r'construction|engineer|electrical|plumb|renovat|contractor|builder', re.I), '建筑工程'),
    (re.compile(r'repair|craft|car_repair|metal|wood|handicraft|joiner|painter', re.I), '制造维修'),
    (re.compile(r'wholesale|trade|trade|export|import', re.I), '贸易'),
    (re.compile(r'freight|logistics|courier|forward|moving|transport|shipping', re.I), '物流运输'),
    (re.compile(r'print|packag', re.I), '印刷包装'),
    (re.compile(r'electronics|electric|hvac|machin|hardware|doityourself|diy', re.I), '电子机电'),
    (re.compile(r'food|grocery|bakery|butcher|greengrocer|seafood|restaurant|fast_food', re.I), '餐饮食品'),
    (re.compile(r'clothes|garment|textile|fashion|tailor|fabric', re.I), '服装纺织'),
    (re.compile(r'jewelry|jewellery|gold', re.I), '珠宝首饰'),
    (re.compile(r'account|audit|consult|lawyer|marketing|design|advertis|it\b|software|computer', re.I), '专业服务'),
    (re.compile(r'bank|atm|finance|insur|money', re.I), '金融'),
    (re.compile(r'doctor|clinic|dentist|pharmacy|medical|veterinary|optician|hospital', re.I), '医疗'),
    (re.compile(r'beauty|hair|spa|nail|massage', re.I), '美容美发'),
]


def load_state():
    if os.path.exists(STATE):
        with open(STATE, encoding='utf-8') as f:
            return json.load(f)
    return {'done': {}, 'seen_keys': []}


def save_state(st):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, STATE)


def cells():
    lat0, lon0, lat1, lon1 = BBOX
    out = []
    lat = lat0
    while lat < lat1:
        lon = lon0
        while lon < lon1:
            out.append((round(lat, 3), round(lon, 3),
                        round(min(lat + CELL, lat1), 3), round(min(lon + CELL, lon1), 3)))
            lon += CELL
        lat += CELL
    return out


def query_cell(south, west, north, east):
    q = (f'[out:json][timeout:{TIMEOUT}];'
         f'(nwr["contact:phone"]({south},{west},{north},{east});'
         f'nwr["phone"]({south},{west},{north},{east});'
         f'nwr["contact:email"]({south},{west},{north},{east});'
         f'nwr["email"]({south},{west},{north},{east}););out center tags;')
    body = urllib.parse.urlencode({'data': q}).encode()
    last_err = None
    for attempt in range(RETRY):
        ep = ENDPOINTS[attempt % len(ENDPOINTS)]
        try:
            req = urllib.request.Request(ep, data=body, headers={'User-Agent': UA})
            d = json.load(urllib.request.urlopen(req, timeout=TIMEOUT))
            return d.get('elements', [])
        except Exception as e:
            last_err = e
            ename = type(e).__name__
            # 429/限流类错误等更久
            wait = 60 * (attempt + 1) if '429' in str(getattr(e, 'headers', '') or '') or 'Too Many' in str(e) or ename == 'HTTPError' else 15 * (attempt + 1)
            print(f'  [重试 {attempt + 1}/{RETRY}] {ep.split("/")[2]} 失败: {ename}, {wait}s 后换端点', flush=True)
            time.sleep(wait)
    print(f'  [放弃] 本格查询失败: {type(last_err).__name__}: {str(last_err)[:80]}', flush=True)
    return None


def pick_phone(tags):
    raw = (tags.get('phone') or tags.get('contact:phone') or '').strip()
    if not raw:
        return ''
    # 多号码按分隔符拆, 取第一个合法 HK 号
    for part in re.split(r'[,;/、]', raw):
        d = re.sub(r'\D', '', part)
        if len(d) == 8 and d[0] in '23569':
            return f'+852 {d[:4]} {d[4:]}'
        if len(d) == 11 and d.startswith('852') and d[3] in '23569':
            return f'+852 {d[3:7]} {d[7:]}'
    return ''


def pick_email(tags):
    raw = (tags.get('email') or tags.get('contact:email') or '').strip()
    if not raw:
        return ''
    m = re.search(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}', raw)
    return m.group(0).lower() if m else ''


def map_cat(tags):
    blob = ' '.join(str(v) for k, v in tags.items()
                    if k in ('shop', 'office', 'craft', 'amenity', 'industrial', 'building'))
    for pat, c in CAT_MAP:
        if pat.search(blob):
            return c
    return '商贸服务'


def main():
    ap = argparse.ArgumentParser(description='OSM Overpass 香港 POI 采集')
    ap.add_argument('--max-cells', type=int, default=0, help='本次最多扫多少格, 0=全部')
    ap.add_argument('--refresh', action='store_true', help='忽略断点全量重扫')
    args = ap.parse_args()

    os.makedirs(DATA, exist_ok=True)
    st = load_state()
    if args.refresh:
        st['done'] = {}
    done = st['done']

    all_cells = cells()
    todo = [c for c in all_cells if f'{c[0]}_{c[1]}' not in done]
    if args.max_cells:
        todo = todo[:args.max_cells]
    print(f'[网格] 共 {len(all_cells)} 格 | 断点已完成 {len(all_cells) - len([c for c in all_cells if f"{c[0]}_{c[1]}" not in done])} | 本次扫描 {len(todo)}')

    n_new = 0
    fh = open(JSONL, 'a', encoding='utf-8')
    seen_keys = set(st.get('seen_keys', []))
    try:
        for i, (s, w, n, e) in enumerate(todo):
            key = f'{s}_{w}'
            els = query_cell(s, w, n, e)
            if els is None:
                continue   # 失败不记 done, 下次重试
            added = 0
            for el in els:
                tags = el.get('tags') or {}
                name = (tags.get('name') or tags.get('name:en') or tags.get('name:zh') or '').strip()
                phone = pick_phone(tags)
                email = pick_email(tags)
                if not name or (not phone and not email):
                    continue
                if CHAIN_BRANDS.search(name):
                    continue
                k = f"{el.get('type')}/{el.get('id')}"
                if k in seen_keys:
                    continue
                seen_keys.add(k)
                rec = {'key': k, 'name': name, 'phone': phone, 'email': email,
                       'lat': el.get('lat') or (el.get('center') or {}).get('lat'),
                       'lon': el.get('lon') or (el.get('center') or {}).get('lon'),
                       'osm_cat': map_cat(tags)}
                fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
                added += 1
            n_new += added
            done[key] = datetime.date.today().isoformat()
            if (i + 1) % 5 == 0 or i == len(todo) - 1:
                save_state(st)
                print(f'[{i + 1}/{len(todo)}] 格完成 | 本次新增 {n_new} 条', flush=True)
            time.sleep(CELL_SLEEP)
    finally:
        fh.close()
        save_state(st)
    print(f'[完成] 新增记录 {n_new} 条 -> {JSONL}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
