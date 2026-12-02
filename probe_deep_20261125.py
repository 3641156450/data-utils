# -*- coding: utf-8 -*-
"""深挖 expressbusinessdirectory + asiaxpat 结构: 分类/公司页/联系方式完整性。
用法: python probe_deep_20261125.py [--proxy ...]
输出: 控制台 + data/probe_deep_20261125.json
"""
import argparse
import json
import os
import re
import ssl
import sys
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'probe_deep_20261125.json')
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0')
TEL_RE = re.compile(r'(?<!\d)(?:\+?852[\s-]?)?[2369]\d{7}(?!\d)')
EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def fetch(url, proxy, timeout=30, referer=None):
    ph = urllib.request.ProxyHandler(
        {'http': proxy, 'https': proxy} if proxy else {})
    opener = urllib.request.build_opener(ph, urllib.request.HTTPSHandler(context=CTX))
    hdrs = {'User-Agent': UA, 'Accept-Language': 'en;q=0.9', 'Accept': 'text/html'}
    if referer:
        hdrs['Referer'] = referer
    req = urllib.request.Request(url, headers=hdrs)
    with opener.open(req, timeout=timeout) as r:
        return r.read().decode('utf-8', 'replace')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--proxy', default='http://127.0.0.1:7890')
    args = ap.parse_args()
    res = {}

    # ---- ExpressBusinessDirectory: 抓 HK 总览页的分类结构 ----
    html = fetch('https://www.expressbusinessdirectory.com/Companies/Hong-Kong', args.proxy)
    cats = sorted(set(re.findall(r'href="(/(?:[A-Za-z0-9-]+/)+Hong-Kong)"', html)))
    res['ebd_categories_on_overview'] = len(cats)
    res['ebd_cat_samples'] = cats[:15]
    # 总览页上的公司条目链接
    cos = sorted(set(re.findall(r'href="(/[^"]+/Hong-Kong/\d+)"', html)))
    res['ebd_companies_on_overview'] = len(cos)
    res['ebd_company_samples'] = cos[:10]
    if cos:
        # 深挖一个公司详情页: 电话/邮箱完整性
        d = fetch('https://www.expressbusinessdirectory.com' + cos[0], args.proxy)
        res['ebd_detail_size'] = len(d)
        res['ebd_detail_tels'] = list(dict.fromkeys(TEL_RE.findall(d)))[:6]
        res['ebd_detail_emails'] = list(dict.fromkeys(
            e.lower() for e in EMAIL_RE.findall(d)))[:6]
    if cats:
        # 深挖一个分类页: 公司数/分页结构
        c = fetch('https://www.expressbusinessdirectory.com' + cats[0], args.proxy)
        res['ebd_catpage_size'] = len(c)
        res['ebd_catpage_companies'] = len(set(
            re.findall(r'href="(/[^"]+/Hong-Kong/\d+)"', c)))
        pages = sorted(set(re.findall(r'href="([^"]*Hong-Kong[^"]*\?p=\d+|[^"]*/Hong-Kong/\d+/)"',
                                      c)))[:10]
        res['ebd_catpage_pager'] = pages
        res['ebd_catpage_tels'] = len(TEL_RE.findall(c))

    # ---- AsiaXpat: professional-services 分类结构 (分段 try, 带 Referer) ----
    try:
        h2 = fetch('https://hongkong.asiaxpat.com/directories/professional-services',
                   args.proxy)
        subs = sorted(set(re.findall(r'href="(/directories/[a-z0-9-]+(?:/[a-z0-9-]+)?)"', h2)))
        res['ax_subdirs'] = len(subs)
        res['ax_sub_samples'] = subs[:20]
        res['ax_tel_total'] = len(TEL_RE.findall(h2))
        if subs:
            s = fetch('https://hongkong.asiaxpat.com' + subs[0], args.proxy,
                      referer='https://hongkong.asiaxpat.com/directories/professional-services')
            res['ax_subpage'] = subs[0]
            res['ax_subpage_size'] = len(s)
            res['ax_subpage_tels'] = len(TEL_RE.findall(s))
            res['ax_subpage_emails'] = len(EMAIL_RE.findall(s))
    except Exception as e:
        res['ax_error'] = f'{type(e).__name__}: {str(e)[:150]}'

    print(json.dumps(res, ensure_ascii=False, indent=1))
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
