# -*- coding: utf-8 -*-
"""xxxxxxx 8 xxxx：phonexxxxxsourcexxx（xxxxxx）。"""
import requests, re, html, sys
sys.stdout.reconfigure(encoding='utf-8')
UA = {'User-Agent': 'Mozilla/5.0'}
items = [
    ('SUM MAN ENGINEERING', '23409355', 'https://www.yelo.rg/category/industrial-equipment/4'),
    ('UNIVERSAL MATERIALS', '86425387', 'https://www.yelo.rg/category/industrial-equipment/4'),
    ('xxxxx', '63308889', 'https://www.yelo.rg/category/logistics'),
    ('Big Orange', '26873288', 'https://www.yelo.rg/category/logistics/2'),
    ('ZENEX TRADING', '29478266', 'https://www.yelo.rg/category/textile'),
    ('SunMarket', '60842760', 'https://www.yelo.rg/category/shippingport-agent'),
    ('A1xx', '60956571', 'https://www.yelo.rg/category/printing'),
    ('CS Sticker', '61741289', 'https://www.yelo.rg/category/printing'),
]
s = requests.Session()
for name, tel, url in items:
    try:
        h = html.unescape(s.get(url, headers=UA, timeout=20).text)
    except Exception as e:
        print(name, 'FETCH-ERR', e); continue
#
    tel_sp = tel[:4] + ' ' + tel[4:]
    d_compact = re.sub(r'\D', '', h)
    in_phone = (tel in d_compact) or (tel_sp in h)
    print(f'{name:22} phonexxx={in_phone} (compact={tel in d_compact})')
