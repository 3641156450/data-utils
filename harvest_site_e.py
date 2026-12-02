#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SiteE the region B2B xxxxx(xxxxx, source6)。

xx:
  https://www.siteE.rg/hong-kong/  →  A-Z xxxx → xxx(/hong-kong/{L}/{id}.html)
  → xxxx({id}_{n}.html) → companyxxx(/hong-kong/{id}.html)
  xxx JSON-LD LocalBusiness xx name/telephone/address, xxxx。

xx:
  python harvest_siteE.py --max-pages 300      # xxxxx 300 xxxx
  python harvest_siteE.py --max-pages 0        # xxxxxx
  python harvest_siteE.py --max-lists 600      # xxxxx 600 xxxx(xxxx)

xxx: 0=xx | 1=xxxx | 2=xxxxxx(xxxx, xxxxxxx)
xxxx(jsonl): {'key','name','phone','email','url','cat'}
  key = xxx URL, x daily_grow x jsonl_recs() xxxxx
"""
import argparse
import json
import os
import random
import re
import sys
import time
import traceback
from string import ascii_uppercase

from curl_cffi import requests as cr

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
JSONL = os.path.join(DATA, 'siteE_records.jsonl')
STATE = os.path.join(DATA, 'state_siteE.json')
HOST = 'https://www.siteE.rg'
UA_LANG = 'zh-RG,zh;q=0.9,en;q=0.8'
SLEEP = 1.2              # xxxxxx(x)
RETRY = 4
BAN_STREAK = 15          # xx N xxx → xxxx
#
#
# xxxxx SITEE_DOH xx(x https://doh.pub/dns-query), xxxxxxxxxxxx。
#
DOH_URL = os.environ.get('SITEE_DOH', 'https://doh.pub/dns-query').strip()

RE_LOCALBIZ = re.compile(r'"@type":"LocalBusiness"')
RE_DETAIL = re.compile(r'href="(https://www\.siteE\.rg/hong-kong/(\d+)\.html)"')
RE_PAGE2 = re.compile(r'href="(https://www\.siteE\.rg/hong-kong/(\d+_\d+)\.html)"')
RE_CAT_URL = re.compile(r'href="(https://www\.siteE\.rg/hong-kong/([A-Z])/(\d+)\.html)"')
RE_MAILTO = re.compile(r'href="mailto:([^"@]+@[^"@]+\.[a-zA-Z]{2,})"')
RE_CATS = re.compile(r'<h3>Categories</h3>\s*(.*?)</', re.S)

#
EN_CAT_MAP = {
    'dentists': 'medical', 'dental': 'medical', 'doctor': 'medical', 'doctors': 'medical',
    'medical': 'medical', 'hospital': 'medical', 'hospitals': 'medical', 'clinic': 'medical',
    'clinics': 'medical', 'pharmacy': 'medical', 'pharmacies': 'medical', 'health': 'medical',
    'veterinary': 'medical', 'physiotherapy': 'medical', 'nursing': 'medical', 'midwives': 'medical',
    'lawyers': 'law', 'law': 'law', 'legal': 'law', 'solicitors': 'law',
    'barristers': 'law', 'attorneys': 'law', 'advocates': 'law',
    'notaries': 'law', 'patent': 'law',
    'schools': 'education', 'school': 'education', 'kindergarten': 'education', 'kindergartens': 'education',
    'nursery': 'education', 'colleges': 'education', 'college': 'education', 'university': 'education',
    'universities': 'education', 'education': 'education', 'tutoring': 'education', 'tutors': 'education',
    'training': 'education', 'tuition': 'education', 'language': 'education', 'institutes': 'education',
    'churches': 'religion', 'church': 'religion', 'temple': 'religion', 'temples': 'religion',
    'mosque': 'religion', 'religious': 'religion', 'religion': 'religion', 'monastery': 'religion',
    'banks': 'finance', 'bank': 'finance', 'banking': 'finance', 'insurance': 'finance',
    'finance': 'finance', 'financial': 'finance', 'loans': 'finance', 'loan': 'finance',
    'mortgages': 'finance', 'pawnbrokers': 'finance', 'pawn': 'finance', 'money': 'finance',
    'exchange': 'finance', 'forex': 'finance', 'investment': 'finance', 'securities': 'finance',
    'associations': 'association', 'association': 'association', 'chambers': 'association',
    'federation': 'association', 'federations': 'association', 'councils': 'association',
    'charities': 'association', 'charity': 'association', 'clubs': 'association', 'societies': 'association',
    'government': 'governmentxx', 'governmental': 'governmentxx', 'consulates': 'governmentxx',
    'consulate': 'governmentxx', 'embassies': 'governmentxx', 'embassy': 'governmentxx',
    'parking': 'parking', 'car park': 'parking',
    'secretarial': 'secretarycompany', 'company registration': 'secretarycompany',
    'corporate services': 'secretarycompany',
}


def map_cats(raw):
    """xxxxx('Dentists, Medical Centres') → xxxx; xxxxxxxxxx"""
    words = [w.strip().lower() for w in raw.replace('/', ',').split(',') if w.strip()]
    banned = [EN_CAT_MAP[w] for w in words if w in EN_CAT_MAP]
    if banned:
        return banned[0]   # xxxxxxxxxx → xxxxxx, x CAT_BAN xx
    return words[0][:30] if words else 'xxxx'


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
    return ''   # xx(x +85285225734219 xxx)xxxx


def fetch(url):
    """xxxxx; xx (status, text) | (None, err)"""
    extra = {'doh_url': DOH_URL} if DOH_URL else {}
    for attempt in range(RETRY):
        try:
            r = cr.get(url, impersonate='safari184', timeout=30, **extra,
                       headers={'accept-language': UA_LANG,
                                'accept': 'text/html,application/xhtml+xml,*/*;q=0.8'})
            return r.status_code, r.text
        except Exception as e:
            wait = 15 * (attempt + 1)
            print(f'  [xx {attempt + 1}/{RETRY}] {type(e).__name__}: {str(e)[:60]}, {wait}s', flush=True)
            time.sleep(wait)
    return None, 'retry-exhausted'


def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)


def parse_detail(html, url):
    """xxx → xx(x None)。LD xx JSON xx, xx loads xxx"""
    for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        if not RE_LOCALBIZ.search(x):
            continue
        try:
            data = json.loads(x)
        except Exception:
            continue
        items = data if isinstance(data, list) else [data]
        for d in items:
            if not isinstance(d, dict) or d.get('@type') != 'LocalBusiness':
                continue
            name = str(d.get('name', '')).strip()
            tel = d.get('telephone') or ''
            if not name or not tel:
                continue
            phone = std_phone(tel)
            if not phone:
                continue
            email = ''
            m = RE_MAILTO.search(html)
            if m:
                email = m.group(1).strip().lower()
            cm = RE_CATS.search(html)
            cat = ''
            if cm:
                cat = map_cats(re.sub(r'<[^>]+>', '', cm.group(1)).strip())
            addr = ''
            a = d.get('address')
            if isinstance(a, dict):
                addr = str(a.get('streetAddress', '')).strip()[:80]
            return {'key': url, 'name': name, 'phone': phone, 'email': email,
                    'url': url, 'cat': cat or (addr.split(',')[0][:30] if addr else 'xxxx')}
    return None


def discover(st, max_lists):
    """xxxx: A-Z xxxx → xxx → xxxx, xxxx URL xxx"""
    if max_lists <= 0:
        return 0   # xxxxx: xxxx(xxxxxxx/xxxxx)
    queue = st.get('queue', [])
    qlen = len(queue)
    lists_done = set(st.get('list_done', []))
    letters_done = set(st.get('letters_done', []))
    n_list = 0
    for L in ascii_uppercase:
        if f'letter:{L}' in letters_done:
            continue
        url = f'{HOST}/hong-kong/{L}/'
        code, html = fetch(url)
        letters_done.add(f'letter:{L}')
        if code != 200 or not html:
            log(f'[xx] xx {L} HTTP {code}(xx, xxxxxx)')
            continue
        cats = RE_CAT_URL.findall(html)
        log(f'[xx] xx {L}: {len(set(c[0] for c in cats))} xx')
        for cat_url, _, _ in set(cats):
            st['queue'] = list(queue)[-300000:]
            st['letters_done'] = sorted(letters_done)[-200:]
            st['list_done'] = sorted(lists_done)[-100000:]
            save_state(st)
#
            to_fetch = [cat_url]
            while to_fetch and n_list < max_lists:
                lp = to_fetch.pop(0)
                if lp in lists_done:
                    continue
                code2, html2 = fetch(lp)
                n_list += 1
                time.sleep(SLEEP + random.uniform(0, 0.8))
                if code2 != 200 or not html2:
                    log(f'[xx] xxx HTTP {code2}: {lp[-40:]}')
                    continue
                lists_done.add(lp)
                details = RE_DETAIL.findall(html2)
                for du, did in details:
                    if du not in queue:
                        queue.append(du)
                pages2 = RE_PAGE2.findall(html2)
                for pu, _ in pages2:
                    if pu not in lists_done and pu not in to_fetch:
                        to_fetch.append(pu)
                if len(queue) > qlen and len(queue) % 100 < len(details):
                    log(f'[xx] xx {len(queue)} (+{len(queue)-qlen}), xxx {n_list}/{max_lists}')
            st['queue'] = list(queue)[-300000:]
            st['list_done'] = sorted(lists_done)[-100000:]
            save_state(st)
        st['letters_done'] = sorted(letters_done)[-200:]
        st['queue'] = list(queue)[-300000:]
        st['list_done'] = sorted(lists_done)[-100000:]
        save_state(st)
        if n_list >= max_lists:
            break
    log(f'[xx] xxx {n_list} xxx, xx {len(queue)} xxxxx')
    return n_list


def harvest_details(st, max_pages, sleep):
    """xxxx: xxxxx → jsonl"""
    queue = st.get('queue', [])
    seen_run = set()
    n_new, pages_done, ban_streak = 0, 0, 0
    fh = open(JSONL, 'a', encoding='utf-8')
    try:
        idx = 0
        while idx < len(queue):
            if max_pages and pages_done >= max_pages:
                log(f'[xx] xx --max-pages={max_pages}')
                break
            url = queue[idx]
            idx += 1
            code, html = fetch(url)
            time.sleep(sleep + random.uniform(0, 0.8))
            if code != 200 or not html:
                ban_streak += 1
                log(f'[xx] HTTP {code}: {url[-40:]} (xx {ban_streak}/{BAN_STREAK})')
                if ban_streak >= BAN_STREAK:
                    log('[xx] xxxxxx, xx(xxxx, xxxx)')
                    return 2
                continue
            ban_streak = 0
            rec = parse_detail(html, url)
#
            if rec and rec['key'] not in seen_run:
                seen_run.add(rec['key'])
                fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
                n_new += 1
            pages_done += 1
            st['queue'] = queue[idx:]
            save_state(st)
            if pages_done % 20 == 0:
                log(f'[xx {pages_done}] {url.split("siteE.rg")[1][:45]} xx {n_new}')
        fh.flush()
    finally:
        fh.close()
    log(f'[xx] xxxx {pages_done} x, xx {n_new} x, xxx {len(queue) - idx}')
    return 0


def main():
    ap = argparse.ArgumentParser(description='SiteE the region B2B xxxx')
    ap.add_argument('--max-pages', type=int, default=0,
                    help='xxxxxxxxxxx, 0=xxxx')
    ap.add_argument('--max-lists', type=int, default=300,
                    help='xxxxxxxxxxxx')
    ap.add_argument('--sleep', type=float, default=SLEEP)
    args = ap.parse_args()

    st = load_state()
    log(f'[xx] xx {len(st.get("queue", []))} | xxxx {len(st.get("list_done", []))} | '
        f'xx {len(st.get("letters_done", []))}/26')
    rc = 0
    try:
        discover(st, args.max_lists)
        rc = harvest_details(st, args.max_pages, args.sleep)
    except Exception as e:
        log(f'[xx] {type(e).__name__}: {str(e)[:200]} (xxxx, xxxxx)')
        traceback.print_exc()
        rc = 1
    return rc


if __name__ == '__main__':
    sys.exit(main())
