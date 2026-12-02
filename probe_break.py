# -*- coding: utf-8 -*-
"""xxxxxx: globalsourcessupplierx + siteAxxx"""
import re, warnings
warnings.filterwarnings('ignore')
from curl_cffi import requests as creq

PX = {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
PH = re.compile(r'(?<!\d)(?:[23569]\d{3}[\s\-]\d{4}|[23569]\d{7})(?!\d)')

def get(url, **kw):
    kw.setdefault('timeout', 35)
    kw.setdefault('verify', False)
    kw.setdefault('impersonate', 'chrome')
    r = creq.get(url, **kw)
    r.encoding = 'utf-8'
    return r

# ---- 1. globalsources: the regionmfgxxxxxsupplierxx ----
try:
    r = get('https://www.globalsources.com/manufacturers/Hong-Kong.html')
    t = r.text
#
    links = re.findall(r'href="(/[^"]*(?:supplier|manufacturer|company|profile)[^"]*)"', t, re.I)
    print('[GS] supplier-ish links:', len(set(links)), list(dict.fromkeys(links))[:5])
#
    links2 = re.findall(r'href="(https://www\.globalsources\.com/[^"]*(?:supplier|manufacturer|company|profile)[^"]*)"', t, re.I)
    print('[GS] full links:', len(set(links2)), list(dict.fromkeys(links2))[:5])
#
    cats = re.findall(r'href="(/manufacturers/[^"]+)"', t, re.I)
    print('[GS] category links:', len(set(cats)), list(dict.fromkeys(cats))[:8])
#
    pages = re.findall(r'href="([^"]*page[^"]*)"', t, re.I)
    print('[GS] page links:', list(dict.fromkeys(pages))[:5])
except Exception as e:
    print('[GS] ERR', str(e)[:100])

# ---- 2. siteA: xxxxxxx ----
try:
    r = get('https://www.siteA.rg/')
    t = r.text
    cats = re.findall(r'href="([^"]*(?:category|categories|browse)[^"]*)"', t, re.I)
    print('[HF] category links:', len(set(cats)), list(dict.fromkeys(cats))[:10])
#
    cats2 = re.findall(r'href="(/[a-z0-9\-]{3,60})(?:/)?"', t)
    from collections import Counter
    print('[HF] path-like:', Counter(cats2).most_common(15))
except Exception as e:
    print('[HF] ERR', str(e)[:100])
print('DONE')
