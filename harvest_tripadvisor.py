# -*- coding: utf-8 -*-
"""
harvest_siteF.py — SiteF the regionxx/xxxxxx(source 4, xx: Cloudflare)

xxxx:
  - curl_cffi safari184 xxxxx + zh-RG xxx, xxx Cloudflare
  - phonexxxxxx ItemList JSON-LD x(name+telephone+url xx), xxxxxx
  - xx /Restaurants-g294217-oa{offset}-Hong_Kong.html, xx 30 x
  - xxxx + xxxxxx + xxxx(state), xsourcex 700 x

xx:
  python harvest_siteF.py                     # xxxx(xxxx)
  python harvest_siteF.py --max-pages 5       # xx: xx 5 x
  python harvest_siteF.py --sleep 2.5         # xxxxxx
  python harvest_siteF.py --category attractions   # xx/xxxx
  python harvest_siteF.py --reset             # xxxxx

xx: data/siteF_records.jsonl  xx: {key, name, phone, email, cuisine, url}
xxx: 0=xx | 2=xxxxxx(xx --proxy xxx --sleep) | 1=xxxx
"""
import argparse
import datetime
import json
import os
import random
import re
import sys
import time

from curl_cffi import requests as cr

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
JSONL = os.path.join(DATA, 'siteF_records.jsonl')
STATE = os.path.join(DATA, 'state_siteF.json')
UA_LANG = 'zh-RG,zh;q=0.9,en;q=0.8'
GEO = 'g294217'          # the region
CATS = {'restaurants': ('Restaurants', 'Restaurant_Review'),
        'attractions': ('Attractions', 'Attraction_Review')}
PAGE_SIZE = 30
SLEEP = 1.8              # xxxx(x), xxxx
RETRY = 4
BAN_STREAK = 8           # xx N xx 200/x ItemList → xxxx

CHAIN_BRANDS = re.compile(
    r'(?i)(McDonald|xxx|xxx|KFC|xxx|Pizza ?Hut|xxx|xxx|Starbucks|xxx|'
    r'Subway|xxx|Fairwood|xxx|Café ?de ?Coral|xxx|xxx|Maxim|xx|'
    r'Burger ?King|xxx|Costa|Pacific ?Coffee|Delifrance|7-?11|Triangle|Café de Coral)')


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
    d = re.sub(r'\D', '', str(raw or ''))
    if len(d) == 11 and d.startswith('852'):
        d = d[3:]
    elif len(d) == 12 and d.startswith('00852'):
        d = d[5:]
    if len(d) == 8 and d[0] in '23569':
        return f'+852 {d[:4]} {d[4:]}'
    return ''


def parse_page(html):
    """ItemList JSON-LD → xxxx"""
    out = []
    for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            d = json.loads(x)
        except Exception:
            continue
        if isinstance(d, dict) and d.get('@type') == 'ItemList':
            for n in d.get('itemListElement', []):
                it = (n or {}).get('item', {})
                if not isinstance(it, dict):
                    continue
                tel = it.get('telephone')
                if not tel:
                    continue
                url = str(it.get('url', ''))
                m = re.search(r'-d(\d+)-', url)
                key = f'TA/d{m.group(1)}' if m else ''
                out.append({'key': key, 'name': str(it.get('name', '')).strip(),
                            'phone': std_phone(tel), 'email': '',
                            'cuisine': str(it.get('servesCuisine', ''))[:80],
                            'url': url.split('?')[0]})
    return out


def fetch(url):
    for attempt in range(RETRY):
        try:
            r = cr.get(url, impersonate='safari184', timeout=30,
                       headers={'accept-language': UA_LANG,
                                'accept': 'text/html,application/xhtml+xml,*/*;q=0.8'})
            return r.status_code, r.text
        except Exception as e:
            wait = 20 * (attempt + 1)
            print(f'  [xx {attempt + 1}/{RETRY}] {type(e).__name__}, {wait}s', flush=True)
            time.sleep(wait)
    return 0, ''


def main():
    ap = argparse.ArgumentParser(description='SiteF the region POI xx')
    ap.add_argument('--category', default='restaurants', choices=sorted(CATS))
    ap.add_argument('--max-pages', type=int, default=0, help='xxxxxxxx, 0=xxxx')
    ap.add_argument('--sleep', type=float, default=SLEEP, help=f'xxxxxx, xx {SLEEP}')
    ap.add_argument('--reset', action='store_true', help='xxxxx')
    args = ap.parse_args()

    os.makedirs(DATA, exist_ok=True)
    st = load_state()
    cat = args.category
    done_pages = set(st.get(f'done_{cat}', []))
    if args.reset:
        done_pages = set()
    seen_keys = set(st.get('seen_keys', []))

    list_seg, _ = CATS[cat]
    n_new, bad_streak, pages_this_run = 0, 0, 0
    fh = open(JSONL, 'a', encoding='utf-8')
    try:
        offset = 0
        while True:
            if args.max_pages and pages_this_run >= args.max_pages:
                print(f'[xx] xx --max-pages={args.max_pages}', flush=True)
                break
            page_no = offset // PAGE_SIZE   # 0 x
            if page_no in done_pages:
                offset += PAGE_SIZE
                page_no = offset // PAGE_SIZE
                continue
            url = f'https://www.siteF.com.rg/{list_seg}-{GEO}-Hong_Kong.html'
            if offset:
                url = f'https://www.siteF.com.rg/{list_seg}-{GEO}-oa{offset}-Hong_Kong.html'
            code, html = fetch(url)
            if code != 200 or not html:
                bad_streak += 1
                print(f'[x {page_no}] HTTP {code} ({bad_streak}/{BAN_STREAK})', flush=True)
                if bad_streak >= BAN_STREAK:
                    print('[xx] xxxxxx, xxxx(xxxx, x --proxy xx --sleep x)', flush=True)
                    return 2
                time.sleep(30)
                continue
            rows = parse_page(html)
            is_challenge = ('cf-chl' in html or 'Just a moment' in html
                            or 'challenge-platform' in html or len(html) < 100000)
            if is_challenge and not rows:
#
                bad_streak += 1
                print(f'[x {page_no}] xxxxx, xxxx ({bad_streak}/{BAN_STREAK})', flush=True)
                if bad_streak >= BAN_STREAK:
                    print('[xx] xxxxxx, xxxx(xxxx, x --proxy xx --sleep x)', flush=True)
                    return 2
                time.sleep(30)
                continue
            added = 0
            for rec in rows:
                if not rec['key'] or not rec['name'] or not rec['phone']:
                    continue
                if CHAIN_BRANDS.search(rec['name']):
                    continue
                if rec['key'] in seen_keys:
                    continue
                seen_keys.add(rec['key'])
                fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
                added += 1
            if not rows or added == 0:
#
                bad_streak += 1
                print(f'[x {page_no}] xx {len(rows)} xxx 0 (xxxx {bad_streak}/{BAN_STREAK})', flush=True)
                if bad_streak >= BAN_STREAK:
                    print('[xx] xxxx/xxx, xxxxxx, xxxx', flush=True)
                    return 0
                done_pages.add(page_no)
                st[f'done_{cat}'] = sorted(done_pages)[-20000:]
                save_state(st)
                offset += PAGE_SIZE
                continue
            bad_streak = 0
            n_new += added
            done_pages.add(page_no)
            pages_this_run += 1
            st[f'done_{cat}'] = sorted(done_pages)[-20000:]
            st['seen_keys'] = list(seen_keys)[-200000:]
            save_state(st)
            print(f'[x {page_no}] {len(rows)} xxphone, xx {added}, xx {n_new}', flush=True)
            offset += PAGE_SIZE
            time.sleep(args.sleep + random.uniform(0, 0.6))
    finally:
        fh.close()
    print(f'[xx] xx {pages_this_run} x, xx {n_new} x -> {JSONL}', flush=True)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        import traceback
        print(f'[xx] {type(e).__name__}: {e}', flush=True)
        traceback.print_exc()
        sys.exit(1)
