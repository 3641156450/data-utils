# -*- coding: utf-8 -*-
"""第二轮深挖: EBD 绝对链接结构 + asiaxpat cookie 会话。
用法: python probe_deep2_20261125.py [--proxy ...]
"""
import argparse
import http.cookiejar
import json
import os
import re
import ssl
import sys
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'probe_deep2_20261125.json')
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0')
TEL_RE = re.compile(r'(?<!\d)(?:\+?852[\s-]?)?[2369]\d{7}(?!\d)')
EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def make_opener(proxy):
    jar = http.cookiejar.CookieJar()
    ph = urllib.request.ProxyHandler(
        {'http': proxy, 'https': proxy} if proxy else {})
    op = urllib.request.build_opener(
        ph, urllib.request.HTTPCookieProcessor(jar),
        urllib.request.HTTPSHandler(context=CTX))
    return op, jar


def fetch(op, url, referer=None, xhr=False):
    hdrs = {'User-Agent': UA, 'Accept-Language': 'en-US,en;q=0.9',
            'Accept': 'text/html,application/xhtml+xml',
            'Sec-Fetch-Mode': 'navigate', 'Sec-Fetch-Site': 'same-origin'}
    if referer:
        hdrs['Referer'] = referer
    if xhr:
        hdrs['X-Requested-With'] = 'XMLHttpRequest'
        hdrs['Accept'] = '*/*'
    req = urllib.request.Request(url, headers=hdrs)
    with op.open(req, timeout=30) as r:
        return r.read().decode('utf-8', 'replace')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--proxy', default='http://127.0.0.1:7890')
    args = ap.parse_args()
    res = {}

    # ---- EBD: 通用 href 扫描看链接结构 ----
    try:
        op, _ = make_opener(args.proxy)
        html = fetch(op, 'https://www.expressbusinessdirectory.com/Companies/Hong-Kong')
        hrefs = re.findall(r'href="([^"]+)"', html)
        res['ebd_href_total'] = len(hrefs)
        # 非静态资源、站点内链接
        inner = [h for h in hrefs if 'expressbusinessdirectory' in h
                 and not re.search(r'\.(css|js|png|jpg|ico)', h)]
        res['ebd_inner_samples'] = inner[:40]
        tel = list(dict.fromkeys(TEL_RE.findall(html)))
        res['ebd_tels'] = tel[:10]
        # 找电话附近文本, 确认是公司条目还是页脚
        ctx = []
        for t in tel[:3]:
            i = html.find(t)
            if i > 0:
                seg = re.sub(r'<[^>]+>', ' ', html[max(0, i - 300):i + 60])
                ctx.append(re.sub(r'\s+', ' ', seg)[-160:])
        res['ebd_tel_context'] = ctx
    except Exception as e:
        res['ebd_error'] = f'{type(e).__name__}: {str(e)[:150]}'

    # ---- AsiaXpat: cookie 会话抓子页 ----
    try:
        op, jar = make_opener(args.proxy)
        base = 'https://hongkong.asiaxpat.com/directories/professional-services'
        h2 = fetch(op, base)
        subs = sorted(set(re.findall(r'href="(/directories/[a-z0-9-]+(?:/[a-z0-9-]+)?)"', h2)))
        res['ax_subdirs'] = len(subs)
        res['ax_sub_samples'] = subs[:20]
        res['ax_tel_total'] = len(TEL_RE.findall(h2))
        if subs:
            s = fetch(op, 'https://hongkong.asiaxpat.com' + subs[0], referer=base)
            res['ax_subpage'] = subs[0]
            res['ax_subpage_size'] = len(s)
            res['ax_subpage_tels'] = len(TEL_RE.findall(s))
            res['ax_subpage_emails'] = len(EMAIL_RE.findall(s))
        res['ax_cookies'] = len(list(jar))
    except Exception as e:
        res['ax_error'] = f'{type(e).__name__}: {str(e)[:150]}'

    print(json.dumps(res, ensure_ascii=False, indent=1))
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
