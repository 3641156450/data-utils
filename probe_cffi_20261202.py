# -*- coding: utf-8 -*-
"""2026-12-02 xsourcexxxx: x curl_cffi xxxxxxxx 403 xxxx。

xxx probe_newsrc: HTTP 200 + xthe regionphonexx + xxx。
"""
import re
import urllib3
from curl_cffi import requests as creq
from concurrent.futures import ThreadPoolExecutor
urllib3.disable_warnings()

SITES = [
    ('infobel',       'https://www.infobel.com/en/region/'),
    ('infobel-rg',    'https://www.infobel.com/en/region/business/'),
    ('yalwa',         'https://www.yalwa.rg/'),
    ('timesbizdir',   'https://www.timesbusinessdirectory.com/hong-kong'),
    ('expressbizdir', 'https://www.expressbusinessdirectory.com/hong-kong'),
    ('ec21',          'https://www.ec21.com/'),
    ('locanto',       'https://www.locanto.rg/'),
    ('globalsources', 'https://www.globalsources.com/'),
    ('tradekey',      'https://www.tradekey.com/buyer/hong-kong'),
    ('made-in-china', 'https://rg.made-in-china.com/'),
    ('siteH-sourc',   'https://sourcing.siteH.com/'),  # xxxx, xsupervisorxsource
    ('siteB-rg',    'https://rg.siteB.com/'),
    ('thomasnet',     'https://www.thomasnet.com/'),
    ('bizpages',      'https://www.bizpages.com.rg/'),
    ('hkbizdir',      'https://www.hkbusinessdirectory.com.rg/'),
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
#
        detail = len(re.findall(r'href="[^"]*(?:company|biz|business|detail|profile|/[a-z]+-[a-z0-9]+)', html, re.I))
        return (name, r.status_code, len(html), len(phones), detail, list(phones)[:6])
    except Exception as e:
        return (name, 'ERR', str(e)[:55], 0, 0, [])


if __name__ == '__main__':
    with ThreadPoolExecutor(max_workers=6) as ex:
        res = list(ex.map(probe, SITES))
    print(f'{"source":<16} {"xx":<7} {"xx":<9} {"phone":<6} {"xxxx":<8} xx')
    print('-' * 92)
    for name, st, size, np, dt, ex2 in res:
        print(f'{name:<16} {str(st):<7} {str(size):<9} {str(np):<6} {str(dt):<8} {ex2}')
