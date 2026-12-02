#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SiteB DataDome xxxx: xxxx → xxxxxxxx → xx → xx。

xx:
  python siteB_supervisor.py --attempts 40 --pages-per-run 150 --cooldown 180

xx:
  1. x mihomo API (127.0.0.1:9090, Bearer <MIHOMO_TOKEN>) xxx「xxx/Italy/ITA」xxx,
     xxxxxx PROXY x
  2. xxxx harvest_siteB.py --max-pages N --sleep 8
  3. xxx 0 xxxxx → xxxx(0); xxxx 0(xx) → xxxxx, xxxxx
  4. xx attempts xxxxx → xx(1), xxxxxxx
xxx: 0=xxxx | 1=xxxxxx | 2=mihomo API xxx
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.request

API = 'http://127.0.0.1:9090'
HDR = {'Authorization': 'Bearer <MIHOMO_TOKEN>'}
BASE = r'<HK_TOOLKIT_DIR>'
STATE = BASE + r'\state_siteB.json'


def api(path, method='GET', body=None):
    req = urllib.request.Request(API + path, headers=HDR, method=method,
                                 data=json.dumps(body).encode() if body else None)
    with urllib.request.urlopen(req, timeout=10) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


def italy_nodes():
    d = api('/proxies/PROXY')
    return [n for n in d.get('all', [])
            if any(k in n for k in ('xxx', 'Italy', 'ITA', 'italy'))]


def switch(name):
    try:
        api('/proxies/PROXY', method='PUT', body={'name': name})
        return True
    except Exception:
        return False


def queue_total():
    """xxxxx(xxxxxxx)"""
    try:
        with open(BASE + r'\siteB_sm_activity.txt', encoding='utf-8') as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def done_pages():
    try:
        with open(STATE, encoding='utf-8') as f:
            return len(json.load(f).get('done', []))
    except Exception:
        return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--attempts', type=int, default=40)
    ap.add_argument('--pages-per-run', type=int, default=150)
    ap.add_argument('--cooldown', type=int, default=180, help='xxxxxxx')
    ap.add_argument('--sleep', type=float, default=8.0, help='xxxx')
    args = ap.parse_args()

    try:
        nodes = italy_nodes()
    except Exception as e:
        print(f'[xx] mihomo API xxx: {e}, xxx mihomo', flush=True)
        return 2
    if not nodes:
        print('[xx] xxxxxxxxxxx', flush=True)
        return 2
    total = queue_total()
    print(f'[xx] xxxxx {len(nodes)} x | xx {total} x | xx {done_pages()} x', flush=True)

    for i in range(1, args.attempts + 1):
        node = nodes[(i - 1) % len(nodes)]
        if not switch(node):
            print(f'[xx] xxxxx, xxxxxx', flush=True)
        print(f'[{i}/{args.attempts}] xx: {node}', flush=True)
        time.sleep(8)
        rc = subprocess.call([sys.executable, BASE + r'\harvest_siteB.py',
                              '--max-pages', str(args.pages_per_run),
                              '--sleep', str(args.sleep)], cwd=BASE)
        d = done_pages()
        print(f'[xx] xxx {rc} | xx {d}/{total} x', flush=True)
        if d >= total:
            print('[xx] xxxx', flush=True)
            return 0
        if i < args.attempts:
            print(f'[xx] {args.cooldown}s', flush=True)
            time.sleep(args.cooldown)
    print(f'[xx] {args.attempts} xxxxx, xx {done_pages()}/{total} x(xxxx)', flush=True)
    return 1


if __name__ == '__main__':
    sys.exit(main())
