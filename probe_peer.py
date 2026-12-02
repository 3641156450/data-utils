# -*- coding: utf-8 -*-
"""同行常用路线探测: 地图POI(OSM) + B2B平台 + 分类信息站"""
import requests, re, warnings, json, sys
warnings.filterwarnings('ignore')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36',
     'Accept-Language': 'zh-HK,zh;q=0.9,en;q=0.8'}
PH = re.compile(r'(?<!\d)(?:[23569]\d{3}[\s\-]\d{4}|[23569]\d{7})(?!\d)')

def sec(t):
    print('=' * 60)

# ---- 1. OpenStreetMap Overpass: 香港范围电话POI计数 ----
try:
    q = '''[out:json][timeout:120];
(
 node["phone"](22.15,113.82,22.57,114.41);
 node["contact:phone"](22.15,113.82,22.57,114.41);
 way["phone"](22.15,113.82,22.57,114.41);
 way["contact:phone"](22.15,113.82,22.57,114.41);
);
out count;'''
    r = requests.post('https://overpass-api.de/api/interpreter', data=q, headers=H, timeout=150)
    print('[OSM-count]', r.status_code)
    if r.status_code == 200:
        m = re.search(r'"total":\s*(\d+)', r.text)
        print('  total phone POIs:', m.group(1) if m else '?')
except Exception as e:
    print('[OSM] ERR', str(e)[:100])

# ---- 2. B2B 平台 ----
b2b = {
    'globalsources-root': 'https://www.globalsources.com/',
    'globalsources-hksearch': 'https://www.globalsources.com/search?search_word=hong+kong+manufacturer',
    'ec21-hk': 'https://www.ec21.com/global-marketplace/Hong-Kong/COMPANY.html',
    'ec21-search': 'https://www.ec21.com/en/search/company?keyword=hong+kong',
    'tradekey-hk': 'https://www.tradekey.com/browse-hong-kong-suppliers.html',
    'diytrade': 'https://www.diytrade.com/seller/Hong-Kong/',
    'mic-hk': 'https://hkm.made-in-china.com/',
}
for name, u in b2b.items():
    try:
        r = requests.get(u, headers=H, timeout=30, verify=False, allow_redirects=True)
        t = r.text
        ph = set(x.replace(' ', '').replace('-', '') for x in PH.findall(t))
        print(f'[B2B] {name}: {r.status_code} len{len(t)} phones{len(ph)} final={r.url[:70]}')
    except Exception as e:
        print(f'[B2B] {name}: ERR {str(e)[:70]}')

# ---- 3. 分类/服务目录站 ----
classified = {
    '88db': 'https://www.88db.com.hk/',
    '88db-listing': 'https://www.88db.com.hk/phol/data/listings.html',
    'asiaxpat-biz': 'https://hongkong.asiaxpat.com/directory/',
    'hkmads': 'https://www.hkmads.com/',
}
for name, u in classified.items():
    try:
        r = requests.get(u, headers=H, timeout=30, verify=False, allow_redirects=True)
        t = r.text
        ph = set(x.replace(' ', '').replace('-', '') for x in PH.findall(t))
        print(f'[CLS] {name}: {r.status_code} len{len(t)} phones{len(ph)} final={r.url[:70]}')
    except Exception as e:
        print(f'[CLS] {name}: ERR {str(e)[:70]}')
print('DONE')
