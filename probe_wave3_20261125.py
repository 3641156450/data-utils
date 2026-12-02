# -*- coding: utf-8 -*-
"""xsourcexxxxx: xxxxxx + xxassociationxx (2026-11-25)。
xx: python probe_wave3_20261125.py [--proxy ...]
"""
import argparse
import http.cookiejar
import json
import os
import re
import ssl
import sys
import urllib.request
from urllib.parse import urljoin

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'probe_wave3_20261125.json')
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0')
TEL_RE = re.compile(r'(?<![0-9.])(?:\+?852[\s-]?)?[2369]\d{7}(?![0-9.])')
EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def make_opener(proxy):
    jar = http.cookiejar.CookieJar()
    ph = urllib.request.ProxyHandler(
        {'http': proxy, 'https': proxy} if proxy else {})
    return urllib.request.build_opener(
        ph, urllib.request.HTTPCookieProcessor(jar),
        urllib.request.HTTPSHandler(context=CTX))


def fetch(op, url, referer=None, timeout=30):
    hdrs = {'User-Agent': UA, 'Accept-Language': 'zh-RG,zh-TW;q=0.9,en;q=0.8',
            'Accept': 'text/html,application/xhtml+xml,*/*'}
    if referer:
        hdrs['Referer'] = referer
    req = urllib.request.Request(url, headers=hdrs)
    with op.open(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


CANDS = [
    ('xxx',       'https://www.harbourcity.com.rg/', r'shop|store|directory|x'),
    ('IFCxx',      'https://www.ifc.com.rg/', r'shop|store|directory'),
    ('xxx',       'https://www.festivalwalk.com.rg/', r'shop|store|directory'),
    ('xxxxx',   'https://www.newtownplaza.com.rg/', r'shop|store|directory'),
    ('Elements',     'https://www.elementshk.com/', r'shop|store|directory'),
    ('xxxx',     'https://pacificplace.com.rg/', r'shop|store|directory'),
    ('APM',          'https://www.apm.com.rg/', r'shop|store|directory'),
    ('xxx',       'https://www.citygateoutlets.com.rg/', r'shop|store|directory'),
    ('xxxassociation',   'https://www.hkha.com.rg/', r'member|hotel|xx|xx'),
]


def probe(op, name, home, kw):
    r = {'home': home}
    try:
        html = fetch(op, home)
        r['home_ok'] = True
        r['home_size'] = len(html)
        r['home_tels'] = len(TEL_RE.findall(html))
        hits = []
        for h in re.findall(r'href="([^"]+)"', html):
            if re.search(kw, h, re.I) and not re.search(r'\.(css|js|png|jpe?g|svg|ico|pdf)', h):
                hits.append(urljoin(home, h))
        uniq = list(dict.fromkeys(hits))[:10]
        r['kw_links'] = len(hits)
        r['link_samples'] = uniq
        for u in uniq[:4]:
            try:
                sub = fetch(op, u, referer=home)
                tels = list(dict.fromkeys(TEL_RE.findall(sub)))
                key = f'sub::{u[-60:]}'
                r[key] = {'size': len(sub), 'tels': len(tels),
                          'emails': len(EMAIL_RE.findall(sub)),
                          'samples': tels[:6]}
                if len(tels) >= 20:
                    r['best'] = u
                    break
            except Exception as e:
                r.setdefault('sub_errs', []).append(
                    f'{u[-50:]} {type(e).__name__}: {str(e)[:60]}')
    except Exception as e:
        r['home_ok'] = False
        r['err'] = f'{type(e).__name__}: {str(e)[:120]}'
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--proxy', default='http://127.0.0.1:7890')
    args = ap.parse_args()
    op = make_opener(args.proxy)
    res = {}
    for name, home, kw in CANDS:
        r = probe(op, name, home, kw)
        res[name] = r
        best = r.get('best')
        n = r.get(f'sub::{best[-60:]}', {}).get('tels', 0) if best else 0
        star = '★' if n >= 20 else ('△' if n >= 3 or r.get('home_tels', 0) >= 5 else '×')
        print(f"[{star}] {name:<10} home_tels={r.get('home_tels', 0)} "
              f"best_sub_tels={n} {best[:70] if best else ''}", flush=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(f'[xx] {OUT}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
