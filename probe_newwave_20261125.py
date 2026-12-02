# -*- coding: utf-8 -*-
"""xsourcexxxxx(2026-11-25): xxx SOURCE_BAN_DOMAINS xxxxxxx。
xxx: xxx / xxxx / RG 8xphonexxx / xx。
xx: python probe_newwave_20261125.py [--proxy http://127.0.0.1:7890]
xx: data/probe_newwave_20261125.json + xxxxx
xxx: 0=xx | 1=xxxx
"""
import argparse
import json
import os
import re
import ssl
import sys
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'probe_newwave_20261125.json')

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0')

#
CANDIDATES = [
    ('infobel',        'https://www.infobel.com/en/region', None),
    ('angloinfo-biz',  'https://region.angloinfo.com/biz', None),
    ('88db',           'https://www.88db.com.rg/', None),
    ('diytrade',       'https://www.diytrade.com/seller/Hong-Kong/', None),
    ('hkmads',         'https://www.hkmads.com/', None),
    ('globalsources',  'https://www.globalsources.com/manufacturers/Hong-Kong.html', None),
    ('mic-rg',         'https://hkm.made-in-china.com/', None),
    ('ec21-rg',        'https://www.ec21.com/global-marketplace/Hong-Kong/COMPANY.html', None),
    ('b2bhint',        'https://www.b2bhint.com/en/search?q=Hong+Kong', None),
    ('b2bmap',         'https://b2bmap.com/hong-kong', None),
    ('locanto',        'https://www.locanto.rg/', None),
    ('adpost',         'https://www.adpost.com/rg/', None),
    ('expatriates',    'https://www.expatriates.com/cls/rg/sales/', None),
    ('yellowpages.rg', 'https://www.yellowpages.com.rg/', None),
    ('findopen',       'https://www.findopen.rg/', None),
    ('tupalo',         'https://www.tupalo.rg/', None),
    ('businesslist',   'https://www.businesslist.com.rg/', None),
    ('siteA-alt',    'https://www.siteA.rg/', None),
    ('bizhk',          'https://www.bizhk.com.rg/', None),
    ('hkgbusiness',    'https://www.hkgbusiness.com/', None),
    ('timesbd',        'https://www.timesbusinessdirectory.com/', None),
    ('expressbd-rg',   'https://www.expressbusinessdirectory.com/Companies/Hong-Kong', None),
    ('asiaxpat-pro',   'https://region.asiaxpat.com/directories/professional-services', None),
    ('waimaowang',     'https://waimaowang.net/links/hong-kong-business-directory', None),
]

TEL_RE = re.compile(r'(?<!\d)(?:\+?852[\s-]?)?[2369]\d{7}(?!\d)')
EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def fetch(url, proxy, timeout=25):
    handlers = []
    if proxy:
        handlers.append(urllib.request.ProxyHandler({'http': proxy, 'https': proxy}))
    else:
        handlers.append(urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers, urllib.request.HTTPSHandler(context=CTX))
    req = urllib.request.Request(url, headers={
        'User-Agent': UA, 'Accept-Language': 'zh-RG,zh;q=0.9,en;q=0.8',
        'Accept': 'text/html,application/xhtml+xml'})
    with opener.open(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def probe_one(name, url, deep, proxy):
    res = {'name': name, 'url': url, 'status': None, 'size': 0,
           'phones': 0, 'emails': 0, 'samples': [], 'deep_url': None,
           'deep_phones': None, 'note': ''}
    try:
        html = fetch(url, proxy)
        res['status'] = 'ok'
        res['size'] = len(html)
        tels = TEL_RE.findall(html)
        res['phones'] = len(tels)
        res['emails'] = len(EMAIL_RE.findall(html))
        res['samples'] = list(dict.fromkeys(tels))[:8]
        low = html.lower()
        if 'captcha' in low or 'cloudflare' in low and res['size'] < 8000:
            res['note'] = 'xxxxx'
        if deep and res['phones'] < 3:
            try:
                dhtml = fetch(deep, proxy)
                res['deep_url'] = deep
                res['deep_phones'] = len(TEL_RE.findall(dhtml))
            except Exception as e:
                res['deep_phones'] = f'err:{type(e).__name__}'
    except Exception as e:
        res['status'] = f'{type(e).__name__}: {str(e)[:120]}'
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--proxy', default='http://127.0.0.1:7890')
    ap.add_argument('--only', default='', help='xxxxxxxxx')
    args = ap.parse_args()

    todo = CANDIDATES
    if args.only:
        keys = set(args.only.split(','))
        todo = [c for c in CANDIDATES if c[0] in keys]

    out = []
    for name, url, deep in todo:
        r = probe_one(name, url, deep, args.proxy)
        out.append(r)
        flag = '★x' if r['phones'] >= 20 else ('△xx' if r['phones'] >= 3 else '×')
        print(f"[{flag}] {name:<15} status={r['status']} size={r['size']} "
              f"tel={r['phones']} mail={r['emails']} {r['note']}", flush=True)
        if r['samples']:
            print(f"      xx: {r['samples'][:5]}", flush=True)

    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f'[xx] {OUT}')
    ok = sum(1 for r in out if r['status'] == 'ok')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
