# -*- coding: utf-8 -*-
"""深挖: 抓 globalsources / bizpages / tradekey 的详情页样本, 看电话能否提取。"""
import re
import urllib3
from curl_cffi import requests as creq
urllib3.disable_warnings()
HDRS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                      '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'}
PH = re.compile(r'(?<!\d)(\+?852[\s-]?)?([2-9]\d{7})(?!\d)')
DATE = re.compile(r'^(19|20)\d{6}$')


def get(url):
    try:
        r = creq.get(url, timeout=20, impersonate='chrome', verify=False, headers=HDRS)
        return r.url, r.status_code, r.text or ''
    except Exception as e:
        return url, 'ERR', str(e)


def links(html, base, pat):
    out = []
    for m in re.findall(r'href=["\']([^"\']+)["\']', html, re.I):
        if re.search(pat, m, re.I) and not m.startswith(('#', 'javascript')):
            out.append(m if m.startswith('http') else base.rstrip('/') + '/' + m.lstrip('/'))
    return list(dict.fromkeys(out))[:6]


for name, home, pat in [
    ('globalsources', 'https://www.globalsources.com/', r'(company|supplier|product|/s.+)'),
    ('bizpages', 'https://www.bizpages.com.hk/', r'(company|biz|business|detail|profile)'),
    ('tradekey', 'https://www.tradekey.com/', r'(company|product|supplier|buyer)'),
]:
    print('=' * 90)
    print(f'### {name} home={home}')
    _, st, html = get(home)
    print('home状态', st, '字节', len(html))
    ls = links(html, home, pat)
    print('详情链接样本:')
    for u in ls:
        print('  ', u)
    for u in ls[:3]:
        fu, st2, h2 = get(u)
        phones = set()
        for m in PH.finditer(h2):
            p = m.group(2)
            if not DATE.match(p) and not re.match(r'^(2000|9999|1234)', p):
                phones.add(p)
        # 抓 tel: 链接
        tels = set(re.findall(r'tel:([+\d\s-]{8,16})', h2, re.I))
        print(f'  详情 {st2} 字节{len(h2)} 电话样式={sorted(phones)[:8]} tel={list(tels)[:4]} url={fu[:100]}')
