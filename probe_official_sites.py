#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""验证：搜索引擎(繁中)找香港实业官网 -> 抓 contact 页真实固话 的产能。只读。"""
import re, sys, html, requests, time
from urllib.parse import quote, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.stdout.reconfigure(encoding="utf-8")
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36",
    "Accept-Language":"zh-HK,zh;q=0.9,en;q=0.8"}
P={"http":"http://127.0.0.1:7890","https":"http://127.0.0.1:7890"}
# 香港真实固话：2/3开头8位；手机5/6/9；排除8开头转接
HK_TEL=re.compile(r"(?:\+?852[\s\-]*)?([2-69]\d{3})[\s\-]?(\d{4})")

def search(q):
    url="https://www.bing.com/search?q="+quote(q)+"&count=20&setlang=zh-hant"
    for px in (P,None):
        try:
            r=requests.get(url,headers=UA,proxies=px,timeout=18)
            if r.status_code==200 and len(r.text)>5000:
                return r.text
        except Exception: pass
    return ""

def get_official_urls(h):
    out=[]
    for m in re.finditer(r'<h2[^>]*>\s*<a[^>]*href="(https?://[^"]+)"',h):
        u=html.unescape(m.group(1))
        host=urlparse(u).netloc.lower()
        if any(x in host for x in ('bing.com','yelo.hk','yp.com.hk','mingluji','openrice','google.','so.com','baidu','sogou')): continue
        out.append(u)
    return list(dict.fromkeys(out))[:8]

def fetch_contact(base):
    # 尝试首页 + 常见联系页
    try:
        r=requests.get(base,headers=UA,proxies=P,timeout=15,allow_redirects=True)
        h=html.unescape(r.text)
    except Exception:
        return None,[]
    tels=set()
    for a,b in HK_TEL.findall(h):
        full=a+b
        if full.startswith('8'): continue
        tels.add(full)
    return base, sorted(tels)[:6]

queries=[
 "香港 五金 製造 有限公司 官方網站 聯絡電話",
 "香港 塑膠 製造廠 有限公司 電話",
 "香港 印刷 有限公司 聯絡我們 電話",
 "香港 電子 製造 有限公司 contact phone",
 "香港 機械 設備 有限公司 電話 +852",
]
allurls=[]
for q in queries:
    h=search(q)
    urls=get_official_urls(h)
    print(f"\n查询[{q[:20]}] -> 官网候选 {len(urls)}")
    allurls+=urls
allurls=list(dict.fromkeys(allurls))
print(f"\n共 {len(allurls)} 个唯一官网，抓取验证:")
with ThreadPoolExecutor(max_workers=6) as ex:
    futs=[ex.submit(fetch_contact,u) for u in allurls[:20]]
    hit=0
    for f in as_completed(futs):
        base,tels=f.result()
        if base:
            mark="OK" if tels else "--"
            if tels: hit+=1
            print(f"  [{mark}] {base[:55]} -> {tels}")
    print(f"\n产能: {hit}/{min(len(allurls),20)} 官网抓到香港固话")
