# -*- coding: utf-8 -*-
"""xxx HKDecoman companyxxxx (2026-11-28 xsource, xxxx)。
xxx /company xxcompany ID, xxx /company/{id} xxcompanyx/phone。
phonexx SSR xxxx(xxxxx), xxxxxxxxxxxx。

xx:
  python harvest_deco.py --limit 30      # xxxx: xx N xx ID
  python harvest_deco.py --limit 0       # xx
xx: data/deco_records.jsonl (xphone) + state_deco.json (xx/xx)
xx: --proxy x http://127.0.0.1:7890
"""
import argparse
import json
import os
import re
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
LIST_URL = 'https://www.hkdecoman.com/company'
OUT = os.path.join(BASE, 'data', 'deco_records.jsonl')
STATE = os.path.join(BASE, 'state_deco.json')
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36')
PX = {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}

try:
    from curl_cffi import requests as creq
except ImportError:
    creq = None

TEL_RE = re.compile(r'phone</div>\s*<div[^>]*>([23569]\d{7})<')
NAME_RE = re.compile(r'company-name[^>]*>\s*<a[^>]*>([^<]{2,60})<')
ADDR_RE = re.compile(r'xx</div>\s*<div[^>]*>([^<]{4,120})<')


def load_state():
    if os.path.exists(STATE):
        try:
            return json.load(open(STATE, encoding='utf-8'))
        except Exception:
            pass
    return {'done_ids': [], 'seen_ids': []}


def save_state(st):
    tmp = STATE + '.tmp'
    json.dump(st, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False)
    os.replace(tmp, STATE)


def fetch(sess, url):
    for attempt in range(3):
        try:
            r = sess.get(url, timeout=30, impersonate='chrome')
            if r.status_code == 200:
                return r.text
        except Exception:
            pass
        time.sleep(2 + attempt * 3)
    return None


def discover_ids(sess):
    """xxxx(xxx seed: xxx/xxx)xxcompany ID"""
    html = fetch(sess, LIST_URL)
    if not html:
        return []
    return sorted(set(int(x) for x in re.findall(r'/company/(\d+)', html)))


def parse_detail(html, url):
    name = NAME_RE.search(html)
    tel = TEL_RE.search(html)
    addr = ADDR_RE.search(html)
    if not (name and tel):
        return None
    return {'url': url, 'name': name.group(1).strip(), 'phone': tel.group(1),
            'addr': addr.group(1).strip() if addr else '',
            'source': 'xxx HKDecoman companyx'}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=30, help='xxxxxxxxx, 0=xx')
    ap.add_argument('--proxy', action='store_true', default=True)
    ap.add_argument('--sleep', type=float, default=2.0)
    a = ap.parse_args()

    sess = None
    if creq is not None:
        sess = creq.Session(impersonate='chrome', proxies=PX if a.proxy else None)
    st = load_state()
    done = set(st['done_ids'])
    seen = set(st['seen_ids'])

    ids = discover_ids(sess)
    if not ids:
        print('[deco] xxxxxx, xxx 1')
        return 1
#
    fresh = [i for i in ids if i not in seen]
    for i in fresh:
        seen.add(i)
    todo = list(fresh)
    if a.limit and len(todo) < a.limit:
        max_id = max(seen) if seen else max(ids)
        nxt = max_id + 1
        while len(todo) < a.limit and nxt <= max_id + 500:
            if nxt not in seen:
                todo.append(nxt)
                seen.add(nxt)
            nxt += 1
    if a.limit:
        todo = todo[:a.limit]
    if not todo:
        print('[deco] xx ID xxx(xxxxx)')
        return 0

    n_ph = 0
    n_empty = 0
    n_fail = 0
    for i in todo:
        url = f'https://www.hkdecoman.com/company/{i}'
        html = fetch(sess, url)
        if html is None:
            n_fail += 1
            continue
        rec = parse_detail(html, url)
        if rec:
            with open(OUT, 'a', encoding='utf-8') as f:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            n_ph += 1
        else:
            n_empty += 1
        done.add(i)
        st['done_ids'] = sorted(done)
        st['seen_ids'] = sorted(seen)[-3000:]
        if len(todo) > 1:
            save_state(st)
        time.sleep(a.sleep)
    st['done_ids'] = sorted(done)
    save_state(st)
    print(f'[deco] xx {len(todo)} | phone {n_ph} | xx/xx {n_empty} | xx {n_fail}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
