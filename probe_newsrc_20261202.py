# -*- coding: utf-8 -*-
"""2026-12-02 新源探测: 一批未采过的香港 B2B/商户目录站, 只探测不落库。

判据: HTTP 200 + 页面含香港电话样式([2-9]\d{7}) + 非上司禁源域名 + 可翻页/可枚举。
输出探测报告到 stdout, 供人工挑出可接的源。
"""
import re
import sys
import requests
from concurrent.futures import ThreadPoolExecutor

# 上司 18 禁源 + 已知黄页, 命中即跳
BAN = ('hktdc.com', 'hktb.com', 'yp.com.hk', 'yellowpages.com.hk', 'mingluji.com',
       'openrice.com', 'hksme.hk', 'chamber.org.hk', 'cma.org.hk', 'data.gov.hk',
       'gov.hk', 'google.com/maps', 'yelo.hk', 'partnernet')

CANDIDATES = [
    ('infobel',        'https://www.infobel.com/en/hongkong/'),
    ('hkgbusiness',    'https://www.hkgbusiness.com/'),
    ('bizhk',          'https://www.bizhk.com.hk/'),
    ('88db',           'https://www.88db.com.hk/'),
    ('yalwa',          'https://www.yalwa.hk/'),
    ('timesbizdir',    'https://www.timesbusinessdirectory.com/hong-kong'),
    ('expressbizdir',  'https://www.expressbusinessdirectory.com/hong-kong'),
    ('globalsources',  'https://www.globalsources.com/'),
    ('ec21',           'https://www.ec21.com/'),
    ('tradekey',       'https://www.tradekey.com/'),
    ('made-in-china',  'https://hk.made-in-china.com/'),
    ('yellowpages-hk', 'https://www.yellowpages.com.hk/'),
    ('hkwma',          'https://www.hkwma.org/'),
    ('hkfa',           'https://www.hkfa.hk/'),
    ('hkkp',           'https://www.hkkp.org/'),
    ('hkoptical',      'https://www.hkoptical.org.hk/'),
    ('foundry',        'https://www.foundry.org.hk/'),
    ('asiaxpat',       'https://hongkong.asiaxpat.com/'),
    ('angloinfo',      'https://hongkong.angloinfo.com/'),
    ('locanto',        'https://www.locanto.hk/'),
    ('tupalo',         'https://www.tupalo.hk/'),
    ('restaurantbar',  'https://www.restaurantandbar.com.hk/'),
    ('hkmade',         'https://www.hkmade.com/'),
    ('tdg',            'https://www.tdg.com.hk/'),
    ('ymca',           'https://www.ymca.org.hk/'),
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
        # 粗略排除明显占位号(20000000/99998888 等)
        phones = {p for p in phones if not re.match(r'^(2000\d{4}|99998888|12345678)$', p)}
        return (name, r.status_code, len(html), len(phones), list(phones)[:5])
    except Exception as e:
        return (name, 'ERR', str(e)[:60], 0, 0)


if __name__ == '__main__':
    import urllib3
    urllib3.disable_warnings()
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(probe, CANDIDATES))
    print(f'{"源":<18} {"状态":<8} {"页面字节":<10} {"电话数":<8} 样例')
    print('-' * 88)
    for name, st, size, np, sample in res:
        print(f'{name:<18} {str(st):<8} {str(size):<10} {str(np):<8} {sample}')
