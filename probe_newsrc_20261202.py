# -*- coding: utf-8 -*-
"""2026-12-02 xsourcexx: xxxxxxthe region B2B/xxxxx, xxxxxx。

xx: HTTP 200 + xxxthe regionphonexx([2-9]\d{7}) + xsupervisorxsourcexx + xxx/xxx。
xxxxxxx stdout, xxxxxxxxsource。
"""
import re
import sys
import requests
from concurrent.futures import ThreadPoolExecutor

#
BAN = ('siteH.com', 'hktb.com', 'yp.com.rg', 'yellowpages.com.rg', 'mingluji.com',
       'siteG.com', 'hksme.rg', 'chamber.org.example', 'cma.org.example', 'opendata.example',
       'gov.example', 'google.com/maps', 'yelo.rg', 'partnernet')

CANDIDATES = [
    ('infobel',        'https://www.infobel.com/en/region/'),
    ('hkgbusiness',    'https://www.hkgbusiness.com/'),
    ('bizhk',          'https://www.bizhk.com.rg/'),
    ('88db',           'https://www.88db.com.rg/'),
    ('yalwa',          'https://www.yalwa.rg/'),
    ('timesbizdir',    'https://www.timesbusinessdirectory.com/hong-kong'),
    ('expressbizdir',  'https://www.expressbusinessdirectory.com/hong-kong'),
    ('globalsources',  'https://www.globalsources.com/'),
    ('ec21',           'https://www.ec21.com/'),
    ('tradekey',       'https://www.tradekey.com/'),
    ('made-in-china',  'https://rg.made-in-china.com/'),
    ('yellowpages-rg', 'https://www.yellowpages.com.rg/'),
    ('hkwma',          'https://www.hkwma.org/'),
    ('hkfa',           'https://www.hkfa.rg/'),
    ('hkkp',           'https://www.hkkp.org/'),
    ('hkoptical',      'https://www.hkoptical.org.example/'),
    ('foundry',        'https://www.foundry.org.example/'),
    ('asiaxpat',       'https://region.asiaxpat.com/'),
    ('angloinfo',      'https://region.angloinfo.com/'),
    ('locanto',        'https://www.locanto.rg/'),
    ('tupalo',         'https://www.tupalo.rg/'),
    ('restaurantbar',  'https://www.restaurantandbar.com.rg/'),
    ('hkmade',         'https://www.hkmade.com/'),
    ('tdg',            'https://www.tdg.com.rg/'),
    ('ymca',           'https://www.ymca.org.example/'),
]

HDR = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                     '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'}
PH = re.compile(r'(?<!\d)([23456789]\d{7})(?!\d)')


def probe(item):
    name, url = item
    if any(b in url.lower() for b in BAN):
        return (name, 'BANNED', '-', 0, 0)
    try:
        r = requests.get(url, headers=HDR, timeout=15, verify=False)
        html = r.text or ''
        phones = set(PH.findall(html))
#
        phones = {p for p in phones if not re.match(r'^(2000\d{4}|99998888|12345678)$', p)}
        return (name, r.status_code, len(html), len(phones), list(phones)[:5])
    except Exception as e:
        return (name, 'ERR', str(e)[:60], 0, 0)


if __name__ == '__main__':
    import urllib3
    urllib3.disable_warnings()
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(probe, CANDIDATES))
    print(f'{"source":<18} {"xx":<8} {"xxxx":<10} {"phonex":<8} xx')
    print('-' * 88)
    for name, st, size, np, sample in res:
        print(f'{name:<18} {str(st):<8} {str(size):<10} {str(np):<8} {sample}')
