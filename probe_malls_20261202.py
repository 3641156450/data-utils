# -*- coding: utf-8 -*-
"""2026-12-02 新商场源探测: 香港主要商场官网店铺目录, 找未采过且电话可提取的。

判据: 200 + 店铺列表/详情含香港固话 + 非上司禁源 + 与已采4商场(harbourcity/newtownplaza/
eastpointcity/tsuenwanplaza)不重复。
"""
import re
import urllib3
from curl_cffi import requests as creq
from concurrent.futures import ThreadPoolExecutor
urllib3.disable_warnings()

MALLS = [
    ('pacificplace',   'https://www.pacificplace.com.hk/en/shops'),
    ('hysan',          'https://www.hysan.com.hk/leasing-3/portfolio/'),
    ('landmark',       'https://www.landmark.hk/en/shops'),
    ('timesquare',     'https://www.timessquare.com.hk/en/shop-directory/'),
    ('langhamplace',   'https://www.langhamplace.com.hk/en/directory/shops'),
    ('ifc',            'https://www.ifc.com.hk/en/shops-directory/'),
    ('apm',            'https://www.apm.com.hk/en/shop-directory/'),
    ('k11',            'https://www.k11.com/en/k11-musea/shop-directory'),
    ('megabox',        'https://www.megabox.com.hk/en/shop-directory'),
    ('tmtplaza',       'https://www.tmtplaza.com.hk/en/shop-directory'),
    ('shatinplaza',    'https://www.shatinplaza.com.hk/en/shop-directory'),
    ('newtownplaza',   'https://www.newtownplaza.com.hk/en/shop-directory'),
    ('eastpointcity',  'https://www.eastpointcity.com.hk/en/shop-directory'),
    ('tsuenwanplaza',  'https://www.tsuenwanplaza.com.hk/en/shop-directory'),
    ('harbourcity',    'https://www.harbourcity.com.hk/en/shop-directory'),
    ('belcherbay',     'https://www.belcherbay.com.hk/'),
    ('d2place',        'https://www.d2place.com/'),
    ('theone',         'https://www.theone.com.hk/'),
    ('islandsquare',   'https://www.islandsquare.com.hk/'),
    ('sunplaza',       'https://www.sunplaza.com.hk/'),
    ('tuenmunplaza',   'https://www.tuenmunplaza.com.hk/'),
    ('stjames',        'https://www.stjames.com.hk/'),
    ('wtc',            'https://www.wtc.com.hk/en/shop-directory'),
    ('leisureworld',   'https://www.leisureworld.com.hk/'),
    ('metropark',      'https://www.metropark.com.hk/'),
    ('grandpromenade', 'https://www.grandpromenade.com.hk/'),
    ('oko',            'https://www.oko.com.hk/'),
    ('thelane',        'https://www.thelane.com.hk/'),
    ('mikiki',         'https://www.mikiki.com.hk/'),
    ('v city',         'https://www.vcity.com.hk/'),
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
        shop_links = len(re.findall(r'href=["\'][^"\']*(?:shop|store|dir|tenant|商戶|店铺)[^"\']*["\']', html, re.I))
        return (name, r.status_code, len(html), len(phones), shop_links,
                list(phones)[:5], str(r.url)[:70])
    except Exception as e:
        return (name, 'ERR', str(e)[:55], 0, 0, [], '') if ' ' not in str(e)[:55] else (name,'ERR','timeout',0,0,[],'')


if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(probe, MALLS))
    print(f'{"商场":<18} {"状态":<7} {"字节":<9} {"电话":<6} {"店铺链":<7} 样例')
    print('-' * 100)
    for name, st, size, np, sl, ex2, final in res:
        print(f'{name:<18} {str(st):<7} {str(size):<9} {str(np):<6} {str(sl):<7} {ex2}')
