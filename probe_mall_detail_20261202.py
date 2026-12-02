# -*- coding: utf-8 -*-
"""深挖 thelane / pacificplace / theone 店铺目录: 详情页 URL + 电话提取结构。"""
import re
import urllib3
from curl_cffi import requests as creq
urllib3.disable_warnings()
PH = re.compile(r'(?<!\d)(\+?852[\s-]?)?([23456789]\d{7})(?!\d)')
DATE = re.compile(r'^(19|20)\d{6}$')


def get(url):
    try:
        r = creq.get(url, timeout=22, impersonate='chrome', verify=False)
        return r.url, r.status_code, r.text or ''
    except Exception as e:
        return url, 'ERR', str(e)[:60]


for name, home in [
    ('thelane', 'https://www.thelane.com.hk/'),
    ('pacificplace', 'https://www.pacificplace.com.hk/en/shops'),
]:
    print('=' * 88)
    print('###', name)
    fu, st, html = get(home)
    print('home', st, len(html), fu)
    # 所有店铺详情链接
    hrefs = re.findall(r'href=["\']([^"\']+)["\']', html, re.I)
    cand = [h for h in hrefs if re.search(r'shop|store|directory|dir|tenant|shop-detail|商戶', h, re.I)
            and not re.search(r'\.css|\.js|\.png|\.jpg|#|javascript', h, re.I)]
    cand = list(dict.fromkeys(cand))
    print('候选详情链接', len(cand))
    for h in cand[:15]:
        u = h if h.startswith('http') else home.rstrip('/') + '/' + h.lstrip('/')
        print('   ', u[:120])
    # 抓前几个详情页看结构
    for h in cand[:6]:
        u = h if h.startswith('http') else home.rstrip('/') + '/' + h.lstrip('/')
        fu2, st2, h2 = get(u)
        phones = [p[1] for p in PH.findall(h2) if not DATE.match(p[1])
                  and not re.match(r'^(2000|9999|1234)', p[1])]
        tel = re.findall(r'tel:([+\d\s-]{8,16})', h2, re.I)
        title = re.search(r'<title[^>]*>([^<]{2,100})', h2)
        print(f'  详情 {st2} 字节{len(h2)} 电话={phones[:5]} tel={tel[:3]} 标题={title.group(1).strip()[:50] if title else ""}')
