# -*- coding: utf-8 -*-
"""破反爬矩阵: curl_cffi Chrome指纹 x 直连/代理, 重试全部曾被锁站点"""
import re, sys, warnings
warnings.filterwarnings('ignore')
from curl_cffi import requests as creq

PX = {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
PH = re.compile(r'(?<!\d)(?:[23569]\d{3}[\s\-]\d{4}|[23569]\d{7})(?!\d)')

TARGETS = {
    'kompass-hk': 'https://hk.kompass.com/',
    'kompass-search': 'https://hk.kompass.com/en/search/companies',
    'yalwa': 'https://www.yalwa.hk/',
    'infobel': 'https://www.infobel.com/en/hongkong',
    'globalsources': 'https://www.globalsources.com/manufacturers/Hong-Kong.html',
    'ec21': 'https://www.ec21.com/global-marketplace/Hong-Kong/COMPANY.html',
    'hotfrog': 'https://www.hotfrog.hk/',
    'mic-supplier': 'https://hkm.made-in-china.com/suppliers/',
}

def try_one(name, url, impersonate, proxy):
    kw = dict(timeout=35, verify=False)
    if impersonate:
        kw['impersonate'] = impersonate
    if proxy:
        kw['proxies'] = PX
    try:
        r = creq.get(url, **kw)
        t = r.text or ''
        ph = set(x.replace(' ', '').replace('-', '') for x in PH.findall(t))
        return f'[{r.status_code}] {name}: imp={impersonate} px={bool(proxy)} len{len(t)} phones{len(ph)} final={str(r.url)[:60]}'
    except Exception as e:
        return f'[ERR] {name}: imp={impersonate} px={bool(proxy)} {str(e)[:70]}'

for name, url in TARGETS.items():
    for imp in ['chrome', None]:
        for px in [True, False]:
            print(try_one(name, url, imp, px), flush=True)
    print('-' * 70, flush=True)

# Wikidata via proxy (之前被墙)
try:
    import requests
    q = """SELECT ?item ?itemLabel ?phone WHERE { ?item wdt:P17/wdt:P298 ?cc ; wdt:P1329 ?phone . ?cc wdt:P297 'HK' . SERVICE wikibase:label { bd:serviceParam wikibase:language 'en'. } } LIMIT 500"""
    r = requests.get('https://query.wikidata.org/sparql', params={'query': q, 'format': 'json'},
                     headers={'User-Agent': 'hk-lead-collector/1.0 (contact research)'}, proxies=PX, timeout=60)
    b = r.json()['results']['bindings']
    print(f'[Wikidata] HK companies with phone: {len(b)}')
    for x in b[:8]:
        print('   ', x['itemLabel']['value'], '|', x['phone']['value'])
except Exception as e:
    print('[Wikidata] ERR', str(e)[:80])
print('DONE')
