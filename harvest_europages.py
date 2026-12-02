# -*- coding: utf-8 -*-
"""
harvest_europages.py — Europages the regionsupplierxx（source 3）

xx: europages.co.uk /companies/hong kong.html xx, xxxx application/json
xcompanyx+phone。xxxx bot challenge(202) x, xxx:
  - xx --proxy: xxxx(xxx 2), xxxxx mihomo
  - xx --proxy: x http://127.0.0.1:7890 (mihomo)

xx:
  - xxxx(state), xxx --max-pages xxxxx = xxx
  - TLS xxxx(curl_cffi chrome)
  - xxxx + xx
  - sourcexxxxphonexx

xx:
  python harvest_europages.py                   # xxxx
  python harvest_europages.py --proxy           # x mihomo 7890
  python harvest_europages.py --max-pages 40    # xxxxx 40 x(xx 30)
  python harvest_europages.py --start-page 0    # xx 0 xxxxx

xx: data/europages_records.jsonl  xx: {key, name, phone, email, url}
xxx: 0=xx | 2=xx/xx | 1=xxxx
"""
import argparse
import datetime
import json
import os
import re
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
JSONL = os.path.join(DATA, 'europages_records.jsonl')
STATE = os.path.join(DATA, 'state_europages.json')
LIST_URL = 'https://www.europages.co.uk/companies/hong%20kong.html'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
PAGE_SLEEP = 3.0
RETRY = 3
PHONE_MIN = re.compile(r'(\+?852[-\s]?)?[2-9]\d{3}[-\s]?\d{4}')


def load_state():
    if os.path.exists(STATE):
        with open(STATE, encoding='utf-8') as f:
            return json.load(f)
    return {'next_page': 0, 'seen': [], 'days': {}}


def save_state(st):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, STATE)


def make_session(proxy):
    from curl_cffi import requests as cr
    s = cr.Session(impersonate='chrome')
    if proxy:
        s.proxies = {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
    return s


def fetch_page(s, url):
    last = None
    for attempt in range(RETRY):
        try:
            r = s.get(url, headers={'User-Agent': UA}, timeout=40)
            if r.status_code == 200:
                return r.text
            last = f'HTTP {r.status_code} len={len(r.text)}'
            if r.status_code in (202, 403, 429):
                time.sleep(20 * (attempt + 1))
                continue
            time.sleep(5 * (attempt + 1))
        except Exception as e:
            last = f'{type(e).__name__}: {str(e)[:60]}'
            time.sleep(8 * (attempt + 1))
    print(f'  [xx] {url} -> {last}', flush=True)
    return None


INLINE_RE = re.compile(r'<script type="application/json"[^>]*>(.*?)</script>', re.S)


def walk_phones(o, out):
    """xxxx name/phone xxx"""
    if isinstance(o, dict):
        name = None
        phone = None
        for k, v in o.items():
            kl = k.lower()
            if kl in ('name', 'companyname', 'company_name') and isinstance(v, str):
                name = v.strip()
            if kl in ('phone', 'phonenumber', 'phone_number', 'telephone') and isinstance(v, str):
                if v.strip():
                    phone = v.strip()
        if name and phone:
            out.append((name, phone))
        for v in o.values():
            walk_phones(v, out)
    elif isinstance(o, list):
        for v in o:
            walk_phones(v, out)


def parse_page(html):
    """xxxxx JSON x (name, phone); xxxxxxx"""
    comps = []
    for m in INLINE_RE.findall(html):
        try:
            data = json.loads(m)
        except Exception:
            continue
        walk_phones(data, comps)
    if not comps:
#
        for m in INLINE_RE.findall(html):
            for nm, ph in re.findall(r'"(?:companyName|name)"\s*:\s*"([^"]{3,90})"[^}]{0,600}?"(phone|telephone)"\s*:\s*"([^"]{8,25})"', m):
                comps.append((nm, ph))
    return comps


def main():
    ap = argparse.ArgumentParser(description='Europages the regionsupplierxx')
    ap.add_argument('--proxy', action='store_true', help='x mihomo 127.0.0.1:7890')
    ap.add_argument('--max-pages', type=int, default=30, help='xxxxxxxx')
    ap.add_argument('--start-page', type=int, default=-1, help='xxxxxxx, -1=xxx')
    args = ap.parse_args()

    os.makedirs(DATA, exist_ok=True)
    st = load_state()
    page = args.start_page if args.start_page >= 0 else st.get('next_page', 0)
    seen = set(st.get('seen', []))

    try:
        s = make_session(args.proxy)
    except ImportError:
        print('[xx] x curl_cffi: pip install curl_cffi')
        return 1

    print(f'[xx] xxx {page} | xxxx {args.max_pages} x | xx: {"mihomo 7890" if args.proxy else "xx"}')
    n_new = 0
    blocked = False
    fh = open(JSONL, 'a', encoding='utf-8')
    try:
        for i in range(args.max_pages):
            url = LIST_URL if page == 0 else re.sub(r'\.html$', f'-{page}.html', LIST_URL)
#
            html = fetch_page(s, url)
            if html is None and page > 0:
                url2 = f'{LIST_URL}?page={page + 1}'
                html = fetch_page(s, url2)
            if html is None:
                blocked = True
                break
            if len(html) < 5000:
                print(f'  x {page}: xxxx({len(html)}b), xxxxxxx, xx')
                break
            comps = parse_page(html)
            added = 0
            for name, phone in comps:
                if not PHONE_MIN.search(phone.replace(' ', '')):
                    continue
                key = f'{name}|{re.sub(r"\\D", "", phone)[-8:]}'
                if key in seen:
                    continue
                seen.add(key)
                rec = {'key': key, 'name': name[:120], 'phone': phone,
                       'email': '', 'url': LIST_URL}
                fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
                added += 1
            n_new += added
            print(f'  x {page}: xx {len(comps)} -> xx {added}', flush=True)
            st['next_page'] = page + 1
            st['seen'] = list(seen)[-50000:]
            if (i + 1) % 5 == 0:
                save_state(st)
            page += 1
            time.sleep(PAGE_SLEEP)
    finally:
        fh.close()
        save_state(st)
        if blocked:
            print('[xx] xx challenge xxxxx / xxxxx。'
                  'xx mihomo(xx mihomo-proxy xx)xx --proxy xx, xxxxxx。')
            return 2
    print(f'[xx] xx {n_new} x -> {JSONL} | xx next_page={st["next_page"]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
