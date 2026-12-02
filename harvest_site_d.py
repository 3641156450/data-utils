# -*- coding: utf-8 -*-
"""hellositeD biz xxxxxx (2026-11-28 xx)。
biz storefront xx SEO xxphone+xx, xxxxxxxphonexx。
URL source: data/siteD_merchant_sitemap.xml (6360 x)。

xx:
  python harvest_siteD.py                     # xx(xx state_siteD.json)
  python harvest_siteD.py --workers 12 --limit 100   # xxxx
xx: data/siteD_records.jsonl
xxx: 0=xxxx | 1=xx
"""
import argparse
import json
import os
import re
import sys
import threading
import time

BASE = os.path.dirname(os.path.abspath(__file__))
SITEMAP = os.path.join(BASE, 'data', 'siteD_merchant_sitemap.xml')
OUT = os.path.join(BASE, 'data', 'siteD_records.jsonl')
STATE = os.path.join(BASE, 'state_siteD.json')
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36')
PX = {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
LOCK = threading.Lock()
CNT = {'ok': 0, 'phone': 0, 'nop': 0, 'fail': 0}

try:
    from curl_cffi import requests as creq
except ImportError:
    import urllib.request
    creq = None

TEL_BAD = re.compile(r'^(2000\d{5}|2025\d{5}|2026\d{5}|99998888)$')  # xx/xx
#
PHONE_RE = re.compile(r'>([23456789]\d{7})<')


def fetch(url, sess):
    for attempt in range(3):
        try:
            if sess is not None:
                r = sess.get(url, timeout=30, impersonate='chrome')
                return r.text if r.status_code == 200 else None
            else:
                import urllib.request
                req = urllib.request.Request(url, headers={'User-Agent': UA})
                with urllib.request.urlopen(req, timeout=30) as resp:
                    return resp.read().decode('utf-8', 'ignore')
        except Exception:
            time.sleep(2 + attempt * 3)
    return None


def parse_biz(html, url):
    """xx: x(title/h1) / phone(phonexxx) / xx(xxxxx)"""
    name = ''
    m = re.search(r'<title[^>]*>([^<]{2,120})', html)
    if m:
        name = re.sub(r'\s*\|\s*(hellositeD|siteD).*$', '', m.group(1), flags=re.I).strip()
    if not name:
        m = re.search(r'<h1[^>]*>([^<]{2,80})</h1>', html)
        name = m.group(1).strip() if m else ''
    phone = ''
    m = re.search(r'phone</div><div[^>]*>([23456789]\d{7})<', html)
    if m:
        phone = m.group(1)
    if not phone:
        m = re.search(r'"telephone"\s*:\s*"(\+?852[- ]?)?([23456789]\d{7})"', html)
        if m:
            phone = m.group(2)
    addr = ''
    m = re.search(r'xx</div><div[^>]*>([^<]{4,120})<', html)
    if m:
        addr = m.group(1).strip()
    if not phone or TEL_BAD.match(phone):
        return None
    return {'url': url, 'name': name, 'phone': phone, 'addr': addr,
            'source': 'HelloSiteD biz xx'}


def done_urls():
    done = set()
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as f:
            for line in f:
                try:
                    done.add(json.loads(line)['url'])
                except Exception:
                    pass
#
#
    if os.path.exists(STATE):
        try:
            raw = open(STATE, encoding='utf-8').read()
            if raw.lstrip().startswith('['):
                done |= set(json.loads(raw))
            else:
                done |= {ln.strip() for ln in raw.splitlines() if ln.strip().startswith('http')}
        except Exception:
            pass
    return done


def worker(urls, wid, use_proxy):
    sess = None
    if creq is not None:
        sess = creq.Session(impersonate='chrome',
                            proxies=PX if use_proxy else None)
    for u in urls:
        html = fetch(u, sess)
        with LOCK:
            if html is None:
                CNT['fail'] += 1
                continue
            rec = parse_biz(html, u)
            if rec:
                with open(OUT, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                CNT['phone'] += 1
            else:
                CNT['nop'] += 1
                with open(STATE, 'a', encoding='utf-8') as f:
                    f.write(u + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=12)
    ap.add_argument('--proxy', action='store_true', default=True)
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()

    urls = re.findall(r'<loc>([^<]+)</loc>', open(SITEMAP, encoding='utf-8').read())
    done = done_urls()
    todo = [u for u in urls if u not in done]
    if a.limit:
        todo = todo[:a.limit]
    print(f'total {len(urls)}, done {len(done)}, todo {len(todo)}')
    if not todo:
        return 0

    chunks = [todo[i::a.workers] for i in range(a.workers)]
    ths = [threading.Thread(target=worker, args=(c, i, a.proxy), daemon=True)
           for i, c in enumerate(chunks)]
    t0 = time.time()
    for t in ths:
        t.start()
    for t in ths:
        t.join()
    dt = time.time() - t0
    print(f'[xx] ok(xphone) {CNT["phone"]} | xphone {CNT["nop"]} | '
          f'xx {CNT["fail"]} | xx {dt:.0f}s')
    return 0 if CNT['fail'] < len(todo) * 0.5 else 1


if __name__ == '__main__':
    sys.exit(main())
