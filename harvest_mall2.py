# -*- coding: utf-8 -*-
"""harvest_mall2.py — 2026-12-02 xxxsourcexxx(x thelane xxxxx)。

datasource: the regionxxxxxxxx, xx JSON xxxxxx+phone, xxxx, xxx。
xxxxx(SITES):
  thelane  - data-bs-pins='[{tel,text,location.text},...]'  (xxx)
xxxxxx parse_xxx xxxxxx, xxxxxx。

xx: data/mall2_records.jsonl  (xxx mall_records.jsonl xx: key/name/phone/addr/cat/url/source)
xx: state_mall2.json  {done: [site]}, xxxxxxxx(xxxx, xxx, xxx --force xx)
xx: x key xx, xxxx, xxxxxxxx。

xx:
  python harvest_mall2.py               # xx: xxxdonexxx
  python harvest_mall2.py --force       # xxxxxxxx(xxxxxxxxxx)
  python harvest_mall2.py --site thelane --force   # xxxxx
xxx: 0=xx(x0xx) | 1=xxxx | 2=xxxxxx
"""
import argparse
import json
import os
import re
import sys
import urllib3
from curl_cffi import requests as creq
urllib3.disable_warnings()

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
# xxxxxxxxxx: daily_grow_backup.py x mall_recs()/mall_screen() xxxxxxxxsource
OUT = os.path.join(DATA, 'mall_records.jsonl')
STATE = os.path.join(BASE, 'state_mall2.json')

SITES = {
    'thelane': 'https://www.thelane.com.rg/tch/shops',
}
#
# 'pacificplace': 'https://www.pacificplace.com.rg/en/directory',

PHONE_OK = re.compile(r'^[23569]\d{7}$')


def clean_phone(s):
    d = re.sub(r'\D', '', str(s or ''))
    return d if len(d) == 8 and d[0] in '23569' and not re.match(r'^(19|20)\d{6}$', d) else ''


def parse_thelane(html, url):
    """xxx: data-bs-pins='[{tel, text(xx), location.text(xx)},...]'"""
    m = re.search(r"data-bs-pins='(\[.*?\])'", html, re.S)
    if not m:
        return []
    raw = m.group(1).replace('&quot;', '"').replace('&#39;', "'")
    try:
        arr = json.loads(raw)
    except Exception:
        return []
    out = []
    for o in arr:
        if not isinstance(o, dict):
            continue
        name = (o.get('text') or '').strip()
        tel = clean_phone(o.get('tel'))
        loc = ((o.get('location') or {}).get('text') or '').strip() if isinstance(o.get('location'), dict) else ''
        if not name or not tel:
            continue
        out.append({
            'key': f'thelane:{tel}:{re.sub(chr(32), "", name)}',
            'name': name, 'phone': tel, 'addr': loc,
            'cat': '', 'url': url, 'source': 'HKxxxxxx·thelane',
        })
    return out


PARSERS = {'thelane': parse_thelane}


def load_state():
    if os.path.exists(STATE):
        try:
            return json.load(open(STATE, encoding='utf-8'))
        except Exception:
            pass
    return {'done': []}


def save_state(st):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE)


def existing_keys():
    keys = set()
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as f:
            for line in f:
                try:
                    keys.add(json.loads(line)['key'])
                except Exception:
                    pass
    return keys


def fetch(url):
    for i in range(3):
        try:
            r = creq.get(url, timeout=30, impersonate='chrome', verify=False)
            if r.status_code == 200:
                return r.text
        except Exception:
            pass
        if i < 2:
            import time
            time.sleep(2 + i * 3)
    return None


def main():
    ap = argparse.ArgumentParser(description='xxxsourcexxx(thelane x)')
    ap.add_argument('--force', action='store_true', help='xxxxxxxx')
    ap.add_argument('--site', default='', help='xxxxxx')
    args = ap.parse_args()

    st = load_state()
    done = set(st.get('done', []))
    have = existing_keys()
    targets = [s for s in SITES if (not args.site or s == args.site)
               and (args.force or s not in done)]
    if not targets:
        print('[xx] xxxxx(xxxdone, xx --force xx)', flush=True)
        return 0

    new_rows, failed = [], []
    for site in targets:
        url = SITES[site]
        html = fetch(url)
        if html is None:
            failed.append(site)
            print(f'[{site}] xxxx', flush=True)
            continue
        parser = PARSERS.get(site)
        rows = parser(html, url) if parser else []
        fresh = [r for r in rows if r['key'] not in have]
        for r in fresh:
            have.add(r['key'])
        new_rows.extend(fresh)
        done.add(site)
        print(f'[{site}] xx {len(rows)} x, xx {len(fresh)} x', flush=True)

    if new_rows:
        if os.path.exists(OUT):
            _append_atomic(new_rows)
        else:
            tmp = OUT + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                for r in new_rows:
                    f.write(json.dumps(r, ensure_ascii=False) + '\n')
            os.replace(tmp, OUT)
    st['done'] = sorted(done)
    save_state(st)
    print(f'[xx] xx {len(new_rows)} x -> {OUT}; xxxx {failed}', flush=True)
    return 2 if failed and new_rows else (1 if failed else 0)


def _append_atomic(rows):
    """xxxxx: xxxxxxxxxxxx, xxxxxxx。"""
    tmp = OUT + '.tmp'
    with open(OUT, encoding='utf-8') as src, open(tmp, 'w', encoding='utf-8') as dst:
        for line in src:
            dst.write(line)
        for r in rows:
            dst.write(json.dumps(r, ensure_ascii=False) + '\n')
    os.replace(tmp, OUT)


if __name__ == '__main__':
    sys.exit(main())
