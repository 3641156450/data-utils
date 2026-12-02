# -*- coding: utf-8 -*-
"""核实全量核验中 8 条待复核：电话是否真在来源页出现（中文乱码另判）。"""
import requests, re, html, sys
sys.stdout.reconfigure(encoding='utf-8')
UA = {'User-Agent': 'Mozilla/5.0'}
items = [
    ('SUM MAN ENGINEERING', '23409355', 'https://www.yelo.hk/category/industrial-equipment/4'),
    ('UNIVERSAL MATERIALS', '86425387', 'https://www.yelo.hk/category/industrial-equipment/4'),
    ('點對點集運', '63308889', 'https://www.yelo.hk/category/logistics'),
    ('Big Orange', '26873288', 'https://www.yelo.hk/category/logistics/2'),
    ('ZENEX TRADING', '29478266', 'https://www.yelo.hk/category/textile'),
    ('SunMarket', '60842760', 'https://www.yelo.hk/category/shippingport-agent'),
    ('A1印衫', '60956571', 'https://www.yelo.hk/category/printing'),
    ('CS Sticker', '61741289', 'https://www.yelo.hk/category/printing'),
]
s = requests.Session()
for name, tel, url in items:
    try:
        h = html.unescape(s.get(url, headers=UA, timeout=20).text)
    except Exception as e:
        print(name, 'FETCH-ERR', e); continue
    # 电话：无空格纯数字，或带空格格式
    tel_sp = tel[:4] + ' ' + tel[4:]
    d_compact = re.sub(r'\D', '', h)
    in_phone = (tel in d_compact) or (tel_sp in h)
    print(f'{name:22} 电话在页面={in_phone} (compact={tel in d_compact})')
