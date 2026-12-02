# -*- coding: utf-8 -*-
"""第三轮: 广撒网香港商场/机构站, 找"目录页内嵌 JSON 电话"结构(像 thelane 那样)。

判据: 页面含 >= 10 个真香港电话 且 有可解析的 JSON/属性结构(店名+电话配对)。
"""
import re
import urllib3
from curl_cffi import requests as creq
from concurrent.futures import ThreadPoolExecutor
urllib3.disable_warnings()

SITES = {
    # 太古系
    'cityplaza':      'https://www.cityplaza.com.hk/en/shop-directory',
    'pacificplace2':  'https://www.pacificplace.com.hk/zh-hk/directory',
    # 恒隆系
    'hysan_landmark': 'https://www.landmark.hk/en/shop-directory',
    'hysan_lee':      'https://www.lee.com.hk/en/shop-directory',
    # 新鸿基
    'apm2':           'https://www.apm.com.hk/en/directory',
    'newtownplaza2':  'https://www.newtownplaza.com.hk/en/shops/directory',
    'tsuenwan2':      'https://www.tsuenwanplaza.com.hk/en/shops/directory',
    # 九仓
    'harbourcity2':   'https://www.harbourcity.com.hk/en/shops',
    # 领展
    'linkhk':         'https://www.linkhk.com/en/shop-directory',
    # 其他
    'thelane2':       'https://www.thelane.com.hk/en/shops',
    'shatinplaza2':   'https://www.shatinplaza.com.hk/en/shop-directory',
    'tmtplaza2':      'https://www.tmtplaza.com.hk/en/shop-directory',
    'mega2':          'https://www.megabox.com.hk/en/shop-directory',
    'langham2':       'https://www.langhamplace.com.hk/en/shop-directory',
    'k11musea':       'https://www.k11.com/en/k11-musea/shop-directory',
    'k11artes':       'https://www.k11.com/en/k11-artes-tree/shop-directory',
    'd2place2':       'https://www.d2place.com/en/shop-directory',
    'theone2':        'https://www.theone.com.hk/en/shop-directory',
    'islandsquare2':  'https://www.islandssquare.com.hk/en/shop-directory',
    'belcher2':       'https://www.belcherbay.com.hk/en/shop-directory',
    'wtc2':           'https://www.wtc.com.hk/en/shop-directory',
    'metroplaza':     'https://www.metroplaza.com.hk/en/shop-directory',
    'greenbelt':      'https://www.greenbelt.com.hk/en/shop-directory',
    'sunshine':       'https://www.sunshinecity.com.hk/',
    'tuenmun2':       'https://www.tuenmunplaza.com.hk/en/shop-directory',
    'tsuenwanplaza3': 'https://www.tsuenwanplaza.com.hk/en/directory',
    'eastpoint2':     'https://www.eastpointcity.com.hk/en/shop-directory',
    'mikiki2':        'https://www.mikiki.com.hk/en/shop-directory',
    'sunplaza2':      'https://www.sunplaza.com.hk/en/shop-directory',
    'vcity2':         'https://www.vcity.com.hk/en/shop-directory',
    'opmall':         'https://www.opmall.com.hk/',
    'hplaza':         'https://www.hplaza.com.hk/',
    'telford':        'https://www.telfordgarden.com.hk/',
    'whampoa':        'https://www.whampoagarden.com.hk/',
    'laguna':         'https://www.lagunaverde.com.hk/',
    'oceanpark':      'https://www.oceanpark.com.hk/',
}

# 真电话样式(无空格8位, 2/3/5/6/9 开头)
PH = re.compile(r'(?<!\d)([23569]\d{7})(?!\d)')
DATE = re.compile(r'^(19|20)\d{6}$')


def probe(item):
    name, url = item
    try:
        r = creq.get(url, timeout=18, impersonate='chrome', verify=False)
        h = r.text or ''
        phones = {p for p in PH.findall(h) if not DATE.match(p)}
        # 结构信号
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
print(f'{"站":<16} {"状态":<6} {"字节":<9} {"电话":<6} {"结构信号":<44} 最终URL')
print('-' * 118)
for name, st, size, np, sig, final in sorted(res, key=lambda x: -x[3]):
    print(f'{name:<16} {str(st):<6} {str(size):<9} {str(np):<6} {str(sig)[:44]:<44} {str(final)[:48]}')
