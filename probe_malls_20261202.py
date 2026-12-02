# -*- coding: utf-8 -*-
"""2026-12-02 xxxsourcexx: the regionxxxxxxxxxx, xxxxxphonexxxx。

xx: 200 + xxxx/xxxthe regionxx + xsupervisorxsource + xxx4xx(harbourcity/newtownplaza/
eastpointcity/tsuenwanplaza)xxx。
"""
import re
import urllib3
from curl_cffi import requests as creq
from concurrent.futures import ThreadPoolExecutor
urllib3.disable_warnings()

MALLS = [
    ('pacificplace',   'https://www.pacificplace.com.rg/en/shops'),
    ('hysan',          'https://www.hysan.com.rg/leasing-3/portfolio/'),
    ('landmark',       'https://www.landmark.rg/en/shops'),
    ('timesquare',     'https://www.timessquare.com.rg/en/shop-directory/'),
    ('langhamplace',   'https://www.langhamplace.com.rg/en/directory/shops'),
    ('ifc',            'https://www.ifc.com.rg/en/shops-directory/'),
    ('apm',            'https://www.apm.com.rg/en/shop-directory/'),
    ('k11',            'https://www.k11.com/en/k11-musea/shop-directory'),
    ('megabox',        'https://www.megabox.com.rg/en/shop-directory'),
    ('tmtplaza',       'https://www.tmtplaza.com.rg/en/shop-directory'),
    ('shatinplaza',    'https://www.shatinplaza.com.rg/en/shop-directory'),
    ('newtownplaza',   'https://www.newtownplaza.com.rg/en/shop-directory'),
    ('eastpointcity',  'https://www.eastpointcity.com.rg/en/shop-directory'),
    ('tsuenwanplaza',  'https://www.tsuenwanplaza.com.rg/en/shop-directory'),
    ('harbourcity',    'https://www.harbourcity.com.rg/en/shop-directory'),
    ('belcherbay',     'https://www.belcherbay.com.rg/'),
    ('d2place',        'https://www.d2place.com/'),
    ('theone',         'https://www.theone.com.rg/'),
    ('islandsquare',   'https://www.islandsquare.com.rg/'),
    ('sunplaza',       'https://www.sunplaza.com.rg/'),
    ('tuenmunplaza',   'https://www.tuenmunplaza.com.rg/'),
    ('stjames',        'https://www.stjames.com.rg/'),
    ('wtc',            'https://www.wtc.com.rg/en/shop-directory'),
    ('leisureworld',   'https://www.leisureworld.com.rg/'),
    ('metropark',      'https://www.metropark.com.rg/'),
    ('grandpromenade', 'https://www.grandpromenade.com.rg/'),
    ('oko',            'https://www.oko.com.rg/'),
    ('thelane',        'https://www.thelane.com.rg/'),
    ('mikiki',         'https://www.mikiki.com.rg/'),
    ('v city',         'https://www.vcity.com.rg/'),
]

PH = re.compile(r'(?<!\d)([23456789]\d{7})(?!\d)')
DATE = re.compile(r'^(19|20)\d{6}$')


def probe(item):
    name, url = item
    try:
        r = creq.get(url, timeout=22, impersonate='chrome', verify=False)
        html = r.text or ''
        phones = {p for p in PH.findall(html) if not DATE.match(p)
                  and not re.match(r'^(2000|9999|1234)', p)}
        shop_links = len(re.findall(r'href=["\'][^"\']*(?:shop|store|dir|tenant|xx|xx)[^"\']*["\']', html, re.I))
        return (name, r.status_code, len(html), len(phones), shop_links,
                list(phones)[:5], str(r.url)[:70])
    except Exception as e:
        return (name, 'ERR', str(e)[:55], 0, 0, [], '') if ' ' not in str(e)[:55] else (name,'ERR','timeout',0,0,[],'')


if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(probe, MALLS))
    print(f'{"xx":<18} {"xx":<7} {"xx":<9} {"phone":<6} {"xxx":<7} xx')
    print('-' * 100)
    for name, st, size, np, sl, ex2, final in res:
        print(f'{name:<18} {str(st):<7} {str(size):<9} {str(np):<6} {str(sl):<7} {ex2}')
