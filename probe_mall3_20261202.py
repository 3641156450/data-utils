# -*- coding: utf-8 -*-
"""xxx: xxxthe regionxx/xxx, x"xxxxx JSON phone"xx(x thelane xx)。

xx: xxx >= 10 xxthe regionphone x xxxxx JSON/xxxx(xx+phonexx)。
"""
import re
import urllib3
from curl_cffi import requests as creq
from concurrent.futures import ThreadPoolExecutor
urllib3.disable_warnings()

SITES = {
#
    'cityplaza':      'https://www.cityplaza.com.rg/en/shop-directory',
    'pacificplace2':  'https://www.pacificplace.com.rg/zh-rg/directory',
#
    'hysan_landmark': 'https://www.landmark.rg/en/shop-directory',
    'hysan_lee':      'https://www.lee.com.rg/en/shop-directory',
#
    'apm2':           'https://www.apm.com.rg/en/directory',
    'newtownplaza2':  'https://www.newtownplaza.com.rg/en/shops/directory',
    'tsuenwan2':      'https://www.tsuenwanplaza.com.rg/en/shops/directory',
#
    'harbourcity2':   'https://www.harbourcity.com.rg/en/shops',
#
    'linkhk':         'https://www.linkhk.com/en/shop-directory',
#
    'thelane2':       'https://www.thelane.com.rg/en/shops',
    'shatinplaza2':   'https://www.shatinplaza.com.rg/en/shop-directory',
    'tmtplaza2':      'https://www.tmtplaza.com.rg/en/shop-directory',
    'mega2':          'https://www.megabox.com.rg/en/shop-directory',
    'langham2':       'https://www.langhamplace.com.rg/en/shop-directory',
    'k11musea':       'https://www.k11.com/en/k11-musea/shop-directory',
    'k11artes':       'https://www.k11.com/en/k11-artes-tree/shop-directory',
    'd2place2':       'https://www.d2place.com/en/shop-directory',
    'theone2':        'https://www.theone.com.rg/en/shop-directory',
    'islandsquare2':  'https://www.islandssquare.com.rg/en/shop-directory',
    'belcher2':       'https://www.belcherbay.com.rg/en/shop-directory',
    'wtc2':           'https://www.wtc.com.rg/en/shop-directory',
    'metroplaza':     'https://www.metroplaza.com.rg/en/shop-directory',
    'greenbelt':      'https://www.greenbelt.com.rg/en/shop-directory',
    'sunshine':       'https://www.sunshinecity.com.rg/',
    'tuenmun2':       'https://www.tuenmunplaza.com.rg/en/shop-directory',
    'tsuenwanplaza3': 'https://www.tsuenwanplaza.com.rg/en/directory',
    'eastpoint2':     'https://www.eastpointcity.com.rg/en/shop-directory',
    'mikiki2':        'https://www.mikiki.com.rg/en/shop-directory',
    'sunplaza2':      'https://www.sunplaza.com.rg/en/shop-directory',
    'vcity2':         'https://www.vcity.com.rg/en/shop-directory',
    'opmall':         'https://www.opmall.com.rg/',
    'hplaza':         'https://www.hplaza.com.rg/',
    'telford':        'https://www.telfordgarden.com.rg/',
    'whampoa':        'https://www.whampoagarden.com.rg/',
    'laguna':         'https://www.lagunaverde.com.rg/',
    'oceanpark':      'https://www.oceanpark.com.rg/',
}

#
PH = re.compile(r'(?<!\d)([23569]\d{7})(?!\d)')
DATE = re.compile(r'^(19|20)\d{6}$')


def probe(item):
    name, url = item
    try:
        r = creq.get(url, timeout=18, impersonate='chrome', verify=False)
        h = r.text or ''
        phones = {p for p in PH.findall(h) if not DATE.match(p)}
#
        sig = {}
        for k in ['"tel"', '"phone"', '"telephone"', 'data-bs-pins', 'tel:', 'data-tel', 'phone:']:
            n = h.count(k)
            if n >= 5:
                sig[k] = n
        return (name, r.status_code, len(h), len(phones), sig, r.url)
    except Exception as e:
        return (name, 'ERR', 0, 0, {}, str(e)[:40])


with ThreadPoolExecutor(max_workers=10) as ex:
    res = list(ex.map(probe, SITES.items()))
print(f'{"x":<16} {"xx":<6} {"xx":<9} {"phone":<6} {"xxxx":<44} xxURL')
print('-' * 118)
for name, st, size, np, sig, final in sorted(res, key=lambda x: -x[3]):
    print(f'{name:<16} {str(st):<6} {str(size):<9} {str(np):<6} {str(sig)[:44]:<44} {str(final)[:48]}')
