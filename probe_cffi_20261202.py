# -*- coding: utf-8 -*-
"""2026-12-02 新源二次探测: 用 curl_cffi 浏览器指纹重试被 403 的目录站。

判据同 probe_newsrc: HTTP 200 + 真香港电话密度 + 可枚举。
"""
import re
import urllib3
from curl_cffi import requests as creq
from concurrent.futures import ThreadPoolExecutor
urllib3.disable_warnings()

SITES = [
    ('infobel',       'https://www.infobel.com/en/hongkong/'),
    ('infobel-hk',    'https://www.infobel.com/en/hongkong/business/'),
    ('yalwa',         'https://www.yalwa.hk/'),
    ('timesbizdir',   'https://www.timesbusinessdirectory.com/hong-kong'),
    ('expressbizdir', 'https://www.expressbusinessdirectory.com/hong-kong'),
    ('ec21',          'https://www.ec21.com/'),
    ('locanto',       'https://www.locanto.hk/'),
    ('globalsources', 'https://www.globalsources.com/'),
    ('tradekey',      'https://www.tradekey.com/buyer/hong-kong'),
    ('made-in-china', 'https://hk.made-in-china.com/'),
    ('hktdc-sourc',   'https://sourcing.hktdc.com/'),  # 仅测连通, 不上司禁源
    ('kompass-hk',    'https://hk.kompass.com/'),
    ('thomasnet',     'https://www.thomasnet.com/'),
    ('bizpages',      'https://www.bizpages.com.hk/'),
    ('hkbizdir',      'https://www.hkbusinessdirectory.com.hk/'),
]

PH = re.compile(r'(?<!\d)([2-9]\d{7})(?!\d)')
DATE = re.compile(r'^(19|20)\d{6}$')


def probe(item):
    name, url = item
    try:
        r = creq.get(url, timeout=20, impersonate='chrome', verify=False)
        html = r.text or ''
        phones = {p for p in PH.findall(html) if not DATE.match(p)
                  and not re.match(r'^(2000|9999|1234)', p)}
        # 找分页/详情链接样式
        detail = len(re.findall(r'href="[^"]*(?:company|biz|business|detail|profile|/[a-z]+-[a-z0-9]+)', html, re.I))
        return (name, r.status_code, len(html), len(phones), detail, list(phones)[:6])
    except Exception as e:
        return (name, 'ERR', str(e)[:55], 0, 0, [])


if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=6) as ex:
        res = list(ex.map(probe, SITES))
    print(f'{"源":<16} {"状态":<7} {"字节":<9} {"电话":<6} {"详情链接":<8} 样例')
    print('-' * 92)
    for name, st, size, np, dt, ex2 in res:
        print(f'{name:<16} {str(st):<7} {str(size):<9} {str(np):<6} {str(dt):<8} {ex2}')
