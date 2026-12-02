# -*- coding: utf-8 -*-
"""深挖破口站点: globalsources供应商页 + hotfrog分类页"""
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

# ---- 1. globalsources: 香港制造商列表页找供应商链接 ----
try:
    r = get('https://www.globalsources.com/manufacturers/Hong-Kong.html')
    t = r.text
    # 找供应商/公司链接
    links = re.findall(r'href="(/[^"]*(?:supplier|manufacturer|company|profile)[^"]*)"', t, re.I)
    print('[GS] supplier-ish links:', len(set(links)), list(dict.fromkeys(links))[:5])
    # 也可能是完整URL
    links2 = re.findall(r'href="(https://www\.globalsources\.com/[^"]*(?:supplier|manufacturer|company|profile)[^"]*)"', t, re.I)
    print('[GS] full links:', len(set(links2)), list(dict.fromkeys(links2))[:5])
    # 找分类页链接
    cats = re.findall(r'href="(/manufacturers/[^"]+)"', t, re.I)
    print('[GS] category links:', len(set(cats)), list(dict.fromkeys(cats))[:8])
    # 找分页
    pages = re.findall(r'href="([^"]*page[^"]*)"', t, re.I)
    print('[GS] page links:', list(dict.fromkeys(pages))[:5])
except Exception as e:
    print('[GS] ERR', str(e)[:100])

# ---- 2. hotfrog: 首页找分类入口 ----
try:
    r = get('https://www.hotfrog.hk/')
    t = r.text
    cats = re.findall(r'href="([^"]*(?:category|categories|browse)[^"]*)"', t, re.I)
    print('[HF] category links:', len(set(cats)), list(dict.fromkeys(cats))[:10])
    # hotfrog 通常 /category/<slug>
    cats2 = re.findall(r'href="(/[a-z0-9\-]{3,60})(?:/)?"', t)
    from collections import Counter
    print('[HF] path-like:', Counter(cats2).most_common(15))
except Exception as e:
    print('[HF] ERR', str(e)[:100])
print('DONE')
