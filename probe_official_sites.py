#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xx：xxxx(xx)xthe regionxxxx -> x contact xxxxx xxx。xx。"""
import re, sys, html, requests, time
from urllib.parse import quote, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.stdout.reconfigure(encoding="utf-8")
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36",
    "Accept-Language":"zh-RG,zh;q=0.9,en;q=0.8"}
P={"http":"http://127.0.0.1:7890","https":"http://127.0.0.1:7890"}
#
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
        if any(x in host for x in ('bing.com','yelo.rg','yp.com.rg','mingluji','siteG','google.','so.com','baidu','sogou')): continue
        out.append(u)
    return list(dict.fromkeys(out))[:8]

def fetch_contact(base):
#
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
 "the region xx mfg ltdcompany xxxx contactphone",
 "the region xx mfgx ltdcompany phone",
 "the region xx ltdcompany contactxx phone",
 "the region xx mfg ltdcompany contact phone",
 "the region xx xx ltdcompany phone +852",
]
allurls=[]
for q in queries:
    h=search(q)
    urls=get_official_urls(h)
    print(f"\nxx[{q[:20]}] -> xxxx {len(urls)}")
    allurls+=urls
allurls=list(dict.fromkeys(allurls))
print(f"\nx {len(allurls)} xxxxx，xxxx:")
with ThreadPoolExecutor(max_workers=6) as ex:
    futs=[ex.submit(fetch_contact,u) for u in allurls[:20]]
    hit=0
    for f in as_completed(futs):
        base,tels=f.result()
        if base:
            mark="OK" if tels else "--"
            if tels: hit+=1
            print(f"  [{mark}] {base[:55]} -> {tels}")
    print(f"\nxx: {hit}/{min(len(allurls),20)} xxxxthe regionxx")
