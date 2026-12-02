#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""YP the regionyellowpagesxxx(xxxxx, source7)。

xx:
  https://www.yp.com.rg/Category/{xx}/zh  →  xxx(/Category/{xx}/{xx}/{xx}/p1/zh)
  → xxxx(p1..pN) → xxxxxx tel:NNNNNNNN + companyx(xx 20 x, xxxxxx)

xx:
  python harvest_yp.py --max-pages 0        # xxxxxx
  python harvest_yp.py --max-pages 200      # xxxxx 200 xxxx
  python harvest_yp.py --rediscover         # xxxxxxx(xxxxxx)

xxx: 0=xx | 1=xxxx | 2=xxxxxx(xxxx, xxxxxxx)
xxxx(jsonl): {'key','name','phone','email','url','cat'}
  key = xxxURL#tel#name(xxxxxxxxxx)
"""
import argparse
import json
import os
import random
import re
import sys
import time
import traceback

from curl_cffi import requests as cr

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
JSONL = os.path.join(DATA, 'yp_records.jsonl')
STATE = os.path.join(DATA, 'state_yp.json')
HOST = 'https://www.yp.com.rg'
SLEEP = 1.0
RETRY = 4
BAN_STREAK = 15

#
TOP_CATS = [
    'Business-Professional-Services', 'Printing-Office-Equipment',
    'Transportation-Logistics', 'Construction-Decoration-Environmental-Engineering',
    'Household-Products-Services-Pets', 'Food-Products-Restaurant-Equipment',
    'Metals-Machinery-Equipment', 'Electronics-Equipment',
    'Plastics-Petro-Chemicals-Chemicals', 'Medical-Beauty-Health-Care-Services',
    'Dining-Entertainment-Shopping-Travel', 'Computer-Information-Technology',
]
RE_SUB = re.compile(r'href="(/Category/[A-Za-z][^"]+/p1/zh)"')
RE_TEL = re.compile(
    r'href="tel:(\d{8})"[^>]*?GoogleAnalytic_ListAction\(\'tel\',\s*\'([^\']+)\'')
RE_TEL_PLAIN = re.compile(r'href="tel:(\d{8})"')

sys.path.insert(0, BASE)
from harvest_siteE import map_cats  # xxxx → xxxxxx, xx ban_rules


def fetch(url):
    """GET xxxxx; xx (status, html|None)"""
    for k in range(RETRY):
        try:
            r = cr.get(url, impersonate='safari184', timeout=25,
                       headers={'Accept-Language': 'zh-RG,zh;q=0.9,en;q=0.8'})
            if r.status_code == 200:
                return 200, r.text
            time.sleep(2 ** k + random.random())
        except Exception:
            time.sleep(2 ** k + random.random())
    return None, None


def load_state():
    if os.path.exists(STATE):
        try:
            with open(STATE, encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {'queue': [], 'done': []}


def save_state(st):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, STATE)


def discover():
    """x 12 xxxxxxxxxx URL(p1/zh); xxxxxxxxx(xxxxxx)"""
    queue = []
    for c in TOP_CATS:
        subs = []
        for attempt in (1, 2):
            code, html = fetch(f'{HOST}/Category/{c}/zh')
            if code != 200:
                continue
            subs = list(dict.fromkeys(RE_SUB.findall(html)))
            if subs:
                break
            time.sleep(3)
        if not subs:
            print(f'[xx] xx {c} xxx 0 xxx, xx(x --rediscover xx)')
            continue
        queue.extend(f'{HOST}{s}' for s in subs)
        print(f'[xx] {c}: {len(subs)} xxx (xx {len(queue)})')
        time.sleep(SLEEP)
    return queue


def parse_list(html, page_url):
    """xxx → xxxx; phone+companyxxxxx"""
    recs, seen = [], set()
    for tel, name in RE_TEL.findall(html):
        name = name.strip()
        if not name or tel in seen:
            continue
        seen.add(tel)
        recs.append({'key': f'{page_url}#{tel}#{name[:40]}',
                     'name': name, 'phone': f'+852 {tel[:4]} {tel[4:]}',
                     'email': '', 'url': page_url,
                     'cat': ''})
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--max-pages', type=int, default=0,
                    help='xxxxxxxxxx; 0=xxxxxx')
    ap.add_argument('--sleep', type=float, default=SLEEP)
    ap.add_argument('--rediscover', action='store_true',
                    help='xxxxxxx(xxxxxx)')
    args = ap.parse_args()

    st = load_state()
    if args.rediscover or not st.get('queue'):
        print('[xx] xxxxxxx...')
        st['queue'] = discover()
        st['done'] = []
        save_state(st)
    print(f'[xx] {len(st["queue"])} xxx, xxx {len(st["done"])}')

    pages = 0       # xxxxx
    total_new = 0
    fail_streak = 0
    out = open(JSONL, 'a', encoding='utf-8')

    for cat_url in st['queue']:
        if cat_url in st['done']:
            continue
        pno = 1
        while True:
            if args.max_pages and pages >= args.max_pages:
                break
            url = re.sub(r'/p\d+/zh$', f'/p{pno}/zh', cat_url)
            code, html = fetch(url)
            if code != 200 or not html:
                fail_streak += 1
                if fail_streak >= BAN_STREAK:
                    print(f'[xx] xx {fail_streak} xxx, xxxx, xxx 2')
                    out.close(); save_state(st); sys.exit(2)
                break
            fail_streak = 0
            pages += 1
            recs = parse_list(html, url)
            n_new = 0
            for r in recs:
                out.write(json.dumps(r, ensure_ascii=False) + '\n')
                n_new += 1
            total_new += n_new
            out.flush()
            if pno % 5 == 0 or (pno == 1 and len(st['queue']) <= 3):
                print(f'[x] p{pno} {url.split("/Category/")[1][:50]}: +{n_new} (xxxx {total_new})')
#
            if not recs:
                break
            if pno >= 200:
                break
            pno += 1
            time.sleep(args.sleep + random.random() * 0.5)
        st['done'].append(cat_url)
        if args.max_pages and pages >= args.max_pages:
            print(f'[xx] xxxxx {args.max_pages}, xxxx')
            break

    out.close()
    save_state(st)
    print(f'[xx] xxxx {pages}, xxx {total_new}, xxxx {len(st["done"])}/{len(st["queue"])}')
    sys.exit(0)


if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        sys.exit(1)
