# -*- coding: utf-8 -*-
"""
harvest_osm.py — OpenStreetMap Overpass xxthe regionxcontactx POI（source 2）

xx:
  - xxxxx, xxxxdataxx
  - RG bbox xxxxxxxx, state xxxx
  - xxxxxxxxxxxxxx/xxx POI (xxx)
  - xxxxxxx + xxxx + xx
  - xx name + (phonexemail) xxx, xxxxxxx(QA xx)xsourcexxx

xx:
  python harvest_osm.py                    # xxxxx(xxxx)
  python harvest_osm.py --max-cells 10     # xxxxx 10 x(xx/xx)
  python harvest_osm.py --refresh          # xxxx, xxxx
  python harvest_osm.py --workers 1        # xx(xxxxxx, xx Overpass xx)

xx: data/osm_records.jsonl  xx: {key, name, phone, email, lat, lon, osm_cat}
xxx: 0=xx | 1=xxxx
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
UA = 'rg-contact-research/1.0 (contact list building; one-off daily)'
ENDPOINTS = [
    'https://overpass-api.de/api/interpreter',
    'https://overpass.kumi.systems/api/interpreter',
]
#
BBOX = (22.15, 113.82, 22.56, 114.44)
CELL = 0.055           # xxxx(x), x 6km
CELL_SLEEP = 3.0       # xxxxxx(xxxx)
RETRY = 4
TIMEOUT = 150

#
CHAIN_BRANDS = re.compile(
    r'(?i)(7-Eleven|Seven[- ]?Eleven|Circle ?K|OKxxx|McDonald|xxx|xxx|'
    r'KFC|xxx|Pizza ?Hut|xxx|xxx|Starbucks|xxx|Subway|xxx|'
    r'Wellcome|xx|Parkn|xx|PNSM|Market Place|fusion|xxxx|U ?Select|'
    r'Costa|Pacific ?Coffee|Arome|Delifrance|Fairwood|xxx|Café ?de ?Coral|'
    r'xxx|xxx|Maxim|xx|KFC|Burger ?King|xxx|DHL|FedEx|UPS|xx|'
    r'HSBC|xx|xx|Hang ?Seng|xx|Bank ?of ?China|xxbank|xxbank|'
    r'xx|Standard ?Chartered|Citi|xx|Hang ?Seng|xxbank|xxbank|'
    r'Wing ?Lung|xx|xxbank|Dah ?Sing|xx|CMB|ICBC|xxbank|xxbank|'
    r'7-?11|Kam ?Kee|xx|Bombay ?Poké|Triple ?O|Oliver.?s ?Super ?Sandwich)')

#
CAT_MAP = [
    (re.compile(r'construction|engineer|electrical|plumb|renovat|contractor|builder', re.I), 'xxxx'),
    (re.compile(r'repair|craft|car_repair|metal|wood|handicraft|joiner|painter', re.I), 'mfgxx'),
    (re.compile(r'wholesale|trade|trade|export|import', re.I), 'xx'),
    (re.compile(r'freight|logistics|courier|forward|moving|transport|shipping', re.I), 'xxxx'),
    (re.compile(r'print|packag', re.I), 'xxxx'),
    (re.compile(r'electronics|electric|hvac|machin|hardware|doityourself|diy', re.I), 'xxxx'),
    (re.compile(r'food|grocery|bakery|butcher|greengrocer|seafood|restaurant|fast_food', re.I), 'xxxx'),
    (re.compile(r'clothes|garment|textile|fashion|tailor|fabric', re.I), 'xxxx'),
    (re.compile(r'jewelry|jewellery|gold', re.I), 'xxxx'),
    (re.compile(r'account|audit|consult|lawyer|marketing|design|advertis|it\b|software|computer', re.I), 'xxxx'),
    (re.compile(r'bank|atm|finance|insur|money', re.I), 'finance'),
    (re.compile(r'doctor|clinic|dentist|pharmacy|medical|veterinary|optician|hospital', re.I), 'medical'),
    (re.compile(r'beauty|hair|spa|nail|massage', re.I), 'xxxx'),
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
#
            wait = 60 * (attempt + 1) if '429' in str(getattr(e, 'headers', '') or '') or 'Too Many' in str(e) or ename == 'HTTPError' else 15 * (attempt + 1)
            print(f'  [xx {attempt + 1}/{RETRY}] {ep.split("/")[2]} xx: {ename}, {wait}s xxxx', flush=True)
            time.sleep(wait)
    print(f'  [xx] xxxxxx: {type(last_err).__name__}: {str(last_err)[:80]}', flush=True)
    return None


def pick_phone(tags):
    raw = (tags.get('phone') or tags.get('contact:phone') or '').strip()
    if not raw:
        return ''
#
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
    return 'xxxx'


def main():
    ap = argparse.ArgumentParser(description='OSM Overpass the region POI xx')
    ap.add_argument('--max-cells', type=int, default=0, help='xxxxxxxx, 0=xx')
    ap.add_argument('--refresh', action='store_true', help='xxxxxxxx')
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
    print(f'[xx] x {len(all_cells)} x | xxxxx {len(all_cells) - len([c for c in all_cells if f"{c[0]}_{c[1]}" not in done])} | xxxx {len(todo)}')

    n_new = 0
    fh = open(JSONL, 'a', encoding='utf-8')
    seen_keys = set(st.get('seen_keys', []))
    try:
        for i, (s, w, n, e) in enumerate(todo):
            key = f'{s}_{w}'
            els = query_cell(s, w, n, e)
            if els is None:
                continue   # xxxx done, xxxx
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
                print(f'[{i + 1}/{len(todo)}] xxx | xxxx {n_new} x', flush=True)
            time.sleep(CELL_SLEEP)
    finally:
        fh.close()
        save_state(st)
    print(f'[xx] xxxx {n_new} x -> {JSONL}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
