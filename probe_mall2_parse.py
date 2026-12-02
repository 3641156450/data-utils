# -*- coding: utf-8 -*-
"""逐个摸清新商场站的电话-店名数据结构, 输出可解析信号供写采集器。"""
import re, json
import urllib3
from curl_cffi import requests as creq
urllib3.disable_warnings()

SITES = {
    'thelane':     'https://www.thelane.com.hk/tch/shops',
    'pacificplace':'https://www.pacificplace.com.hk/en/directory',
    'k11':         'https://www.k11.com/en/k11-musea/shop-directory',
    'megabox':     'https://www.megabox.com.hk/en/shop-directory',
    'theone':      'https://www.theone.com.hk/en/shop-directory',
    'v city':      'https://www.vcity.com.hk/',
    'sunplaza':    'https://www.sunplaza.com.hk/',
    'langhamplace':'https://www.langhamplace.com.hk/en/shop-directory',
    'timesquare':  'https://www.timessquare.com.hk/en/shop-directory',
    'ifc':         'https://www.ifc.com.hk/en/shops-directory/',
}

# 真香港固话/手机(带空格分隔也算): 2/3/5/6/9 开头8位
TEL = re.compile(r'(?<!\d)([23569]\d{3}[\s-]?\d{4})(?!\d)')


def analyze(name, url):
    try:
        r = creq.get(url, timeout=25, impersonate='chrome', verify=False)
        h = r.text or ''
    except Exception as e:
        return name, 'ERR', str(e)[:50], {}, []
    signals = {}
    # JSON 数组字段风格
    for key in ['tel', 'phone', 'telephone', 'telNo', 'contactNumber']:
        n = len(re.findall(r'"%s"\s*:\s*"' % key, h, re.I))
        if n: signals['json_'+key] = n
    # JS 对象风格
    for key in ['tel', 'phone', 'telephone']:
        n = len(re.findall(r'\b%s\s*:\s*["\']' % key, h, re.I))
        if n: signals['js_'+key] = n
    # tel: 链接
    n = len(re.findall(r'href=["\']tel:', h, re.I))
    if n: signals['tel_link'] = n
    # data 属性
    for key in ['data-tel', 'data-phone', 'data-bs-pins', 'data-shop']:
        n = len(re.findall(key, h, re.I))
        if n: signals[key] = n
    tels = set()
    for m in TEL.finditer(h):
        d = re.sub(r'\D', '', m.group(1))
        if len(d) == 8 and not re.match(r'^(19|20)\d{6}$', d):
            tels.add(d)
    return name, r.status_code, f'{len(h)}B', signals, sorted(tels)[:12]


from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=6) as ex:
    res = list(ex.map(lambda kv: analyze(*kv), SITES.items()))
print(f'{"站":<14} {"状态":<7} {"大小":<10} {"电话数":<7} {"信号":<40} 样例电话')
print('-'*120)
for name, st, size, sig, tels in res:
    print(f'{name:<14} {str(st):<7} {size:<10} {len(tels):<7} {str(sig)[:40]:<40} {tels[:5]}')
