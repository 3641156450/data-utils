# -*- coding: utf-8 -*-
"""新源探扫第一波(2026-11-25): 全部为 SOURCE_BAN_DOMAINS 之外的未采站点。
逐站测: 可达性 / 页面大小 / HK 8位电话命中数 / 样例。
用法: python probe_newwave_20261125.py [--proxy http://127.0.0.1:7890]
输出: data/probe_newwave_20261125.json + 控制台表格
退出码: 0=完成 | 1=全站失败
"""
import argparse
import json
import os
import re
import ssl
import sys
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'probe_newwave_20261125.json')

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0')

# (名称, 首页, 深挖页[可选])  深挖页用于确认列表页是否带电话
CANDIDATES = [
    ('infobel',        'https://www.infobel.com/en/hongkong', None),
    ('angloinfo-biz',  'https://hongkong.angloinfo.com/biz', None),
    ('88db',           'https://www.88db.com.hk/', None),
    ('diytrade',       'https://www.diytrade.com/seller/Hong-Kong/', None),
    ('hkmads',         'https://www.hkmads.com/', None),
    ('globalsources',  'https://www.globalsources.com/manufacturers/Hong-Kong.html', None),
    ('mic-hk',         'https://hkm.made-in-china.com/', None),
    ('ec21-hk',        'https://www.ec21.com/global-marketplace/Hong-Kong/COMPANY.html', None),
    ('b2bhint',        'https://www.b2bhint.com/en/search?q=Hong+Kong', None),
    ('b2bmap',         'https://b2bmap.com/hong-kong', None),
    ('locanto',        'https://www.locanto.hk/', None),
    ('adpost',         'https://www.adpost.com/hk/', None),
    ('expatriates',    'https://www.expatriates.com/cls/hk/sales/', None),
    ('yellowpages.hk', 'https://www.yellowpages.com.hk/', None),
    ('findopen',       'https://www.findopen.hk/', None),
    ('tupalo',         'https://www.tupalo.hk/', None),
    ('businesslist',   'https://www.businesslist.com.hk/', None),
    ('hotfrog-alt',    'https://www.hotfrog.hk/', None),
    ('bizhk',          'https://www.bizhk.com.hk/', None),
    ('hkgbusiness',    'https://www.hkgbusiness.com/', None),
    ('timesbd',        'https://www.timesbusinessdirectory.com/', None),
    ('expressbd-hk',   'https://www.expressbusinessdirectory.com/Companies/Hong-Kong', None),
    ('asiaxpat-pro',   'https://hongkong.asiaxpat.com/directories/professional-services', None),
    ('waimaowang',     'https://waimaowang.net/links/hong-kong-business-directory', None),
]

TEL_RE = re.compile(r'(?<!\d)(?:\+?852[\s-]?)?[2369]\d{7}(?!\d)')
EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def fetch(url, proxy, timeout=25):
    handlers = []
    if proxy:
        handlers.append(urllib.request.ProxyHandler({'http': proxy, 'https': proxy}))
    else:
        handlers.append(urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers, urllib.request.HTTPSHandler(context=CTX))
    req = urllib.request.Request(url, headers={
        'User-Agent': UA, 'Accept-Language': 'zh-HK,zh;q=0.9,en;q=0.8',
        'Accept': 'text/html,application/xhtml+xml'})
    with opener.open(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def probe_one(name, url, deep, proxy):
    res = {'name': name, 'url': url, 'status': None, 'size': 0,
           'phones': 0, 'emails': 0, 'samples': [], 'deep_url': None,
           'deep_phones': None, 'note': ''}
    try:
        html = fetch(url, proxy)
        res['status'] = 'ok'
        res['size'] = len(html)
        tels = TEL_RE.findall(html)
        res['phones'] = len(tels)
        res['emails'] = len(EMAIL_RE.findall(html))
        res['samples'] = list(dict.fromkeys(tels))[:8]
        low = html.lower()
        if 'captcha' in low or 'cloudflare' in low and res['size'] < 8000:
            res['note'] = '疑似挑战页'
        if deep and res['phones'] < 3:
            try:
                dhtml = fetch(deep, proxy)
                res['deep_url'] = deep
                res['deep_phones'] = len(TEL_RE.findall(dhtml))
            except Exception as e:
                res['deep_phones'] = f'err:{type(e).__name__}'
    except Exception as e:
        res['status'] = f'{type(e).__name__}: {str(e)[:120]}'
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--proxy', default='http://127.0.0.1:7890')
    ap.add_argument('--only', default='', help='逗号分隔只测指定站')
    args = ap.parse_args()

    todo = CANDIDATES
    if args.only:
        keys = set(args.only.split(','))
        todo = [c for c in CANDIDATES if c[0] in keys]

    out = []
    for name, url, deep in todo:
        r = probe_one(name, url, deep, args.proxy)
        out.append(r)
        flag = '★矿' if r['phones'] >= 20 else ('△有货' if r['phones'] >= 3 else '×')
        print(f"[{flag}] {name:<15} status={r['status']} size={r['size']} "
              f"tel={r['phones']} mail={r['emails']} {r['note']}", flush=True)
        if r['samples']:
            print(f"      样例: {r['samples'][:5]}", flush=True)

    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f'[存档] {OUT}')
    ok = sum(1 for r in out if r['status'] == 'ok')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
