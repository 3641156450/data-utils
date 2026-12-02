# -*- coding: utf-8 -*-
"""新源探扫第二波: 注册名录/商会会员/独立展会参展商 (2026-11-25)。
自动: 抓首页 -> 找 member/exhibitor/register/directory 链接 -> 抓进去数电话。
用法: python probe_wave2_20261125.py [--proxy ...]
输出: data/probe_wave2_20261125.json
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
OUT = os.path.join(BASE, 'data', 'probe_wave2_20261125.json')
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0')
# HK 电话: 8位且首位 2/3/4(部分固话)/6/9, 排除紧跟小数点/更多数字
TEL_RE = re.compile(r'(?<![0-9.])(?:\+?852[\s-]?)?[23469]\d{7}(?![0-9.])')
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
    return op


def fetch(op, url, referer=None, timeout=30):
    hdrs = {'User-Agent': UA, 'Accept-Language': 'zh-HK,zh;q=0.9,en;q=0.8',
            'Accept': 'text/html,application/xhtml+xml,*/*'}
    if referer:
        hdrs['Referer'] = referer
    req = urllib.request.Request(url, headers=hdrs)
    with op.open(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def find_inner(html, base, kw):
    """找含 kw 的站内链接, 返回绝对 URL 列表"""
    out = []
    for h in re.findall(r'href="([^"]+)"', html):
        if not re.search(kw, h, re.I):
            continue
        if h.startswith('http') and 'asiaxpat' not in h and base.split('/')[2] not in h:
            continue
        if h.startswith('/'):
            h = base.rsplit('/', 1)[0] + h if base.count('/') > 2 else base + h
            # 简单归一
            h = re.sub(r'^(https?://[^/]+)', r'\1', h)
            if not h.startswith('http'):
                from urllib.parse import urljoin
                h = urljoin(base, h)
        out.append(h)
    return out


CANDS = [
    ('TIA旅行社注册处', 'https://www.tia.org.hk/', r'register|agent|travel'),
    ('中华总商会CGCC', 'https://www.cgcc.org.hk/', r'member|目录|名錄'),
    ('九龙总商会', 'https://www.kowloonchamber.com/', r'member|目录|名錄'),
    ('CosmoprofAsia', 'https://www.cosmoprofasia.com/', r'exhibitor'),
    ('HOFEX', 'https://www.hofex.com/', r'exhibitor'),
    ('RestaurantBarHK', 'https://www.restaurantandbar.com/', r'exhibitor'),
    ('Build4Asia', 'https://www.build4asia.com/', r'exhibitor'),
    ('APLF皮革展', 'https://www.aplf.com/', r'exhibitor'),
    ('香港贸发局以外: ELE justcheck', 'https://www.hkex.com.hk/', None),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--proxy', default='http://127.0.0.1:7890')
    args = ap.parse_args()
    op = make_opener(args.proxy)
    res = {}
    for name, home, kw in CANDS:
        r = {'home': home}
        try:
            html = fetch(op, home)
            r['home_ok'] = True
            r['home_size'] = len(html)
            r['home_tels'] = len(TEL_RE.findall(html))
            links = find_inner(html, home, kw) if kw else []
            r['kw_links'] = len(links)
            r['link_samples'] = links[:8]
            # 追进第一个最像列表的链接
            for u in links[:3]:
                try:
                    sub = fetch(op, u, referer=home)
                    r['sub'] = u
                    r['sub_size'] = len(sub)
                    tels = list(dict.fromkeys(TEL_RE.findall(sub)))
                    r['sub_tels'] = len(tels)
                    r['sub_samples'] = tels[:8]
                    r['sub_emails'] = len(EMAIL_RE.findall(sub))
                    break
                except Exception as e:
                    r.setdefault('sub_errs', []).append(f'{u[:60]} {type(e).__name__}')
        except Exception as e:
            r['home_ok'] = False
            r['err'] = f'{type(e).__name__}: {str(e)[:120]}'
        res[name] = r
        star = '★' if r.get('sub_tels', 0) >= 15 else ('△' if r.get('sub_tels', 0) >= 3 else '×')
        print(f"[{star}] {name:<18} sub_tels={r.get('sub_tels', 0)} sub={r.get('sub', '')[:70]}",
              flush=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(f'[存档] {OUT}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
