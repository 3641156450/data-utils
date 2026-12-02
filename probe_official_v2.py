#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xxxxxxxx v2：xx Bing ck/a xx -> xx contact xxx。xx。"""
import re, sys, html, base64, requests
from urllib.parse import quote, urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.stdout.reconfigure(encoding="utf-8")
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36",
    "Accept-Language":"zh-RG,zh;q=0.9,en;q=0.8"}
P={"http":"http://127.0.0.1:7890","https":"http://127.0.0.1:7890"}
HK_TEL=re.compile(r"(?:\+?852[\s\-\.]*)?([2-69]\d{3})[\s\-]?(\d{4})")
BLACK=('bing.com','yelo.rg','yp.com.rg','mingluji','siteG','google.','so.com','baidu','sogou','zhihu','baike','discoverregion','siteF','facebook','youtube','instagram','linkedin','alibaba','made-in-china')

def decode_ck(u):
    u=html.unescape(u)
    q=parse_qs(urlparse(u).query)
    for key in ('u','a1'):
        for val in q.get(key,[]):
            s=val
            if s.startswith('a1'): s=s[2:]
            s+='='*(-len(s)%4)
            try:
                d=base64.urlsafe_b64decode(s).decode('utf-8','ignore')
                if d.startswith('http'): return d
            except Exception: pass
    return None

def search(q):
    url="https://www.bing.com/search?q="+quote(q)+"&count=20"
    try:
        r=requests.get(url,headers=UA,proxies=P,timeout=18)
        return html.unescape(r.text)
    except Exception: return ""

def get_official(h):
    out=[]
    for m in re.finditer(r'<h2[^>]*>.*?<a[^>]*href="([^"]+)"',h,re.S):
        u=m.group(1)
        real=decode_ck(u) if 'bing.com/ck/' in u else u
        if not real or not real.startswith('http'): continue
        host=urlparse(real).netloc.lower()
        if any(b in host for b in BLACK): continue
        out.append(real)
    return list(dict.fromkeys(out))[:6]

def fetch_tel(base):
    try:
        r=requests.get(base,headers=UA,proxies=P,timeout=12,allow_redirects=True)
        h=html.unescape(r.text)
    except Exception: return base,[]
    tels=set()
    for a,b in HK_TEL.findall(h):
        full=a+b
        if full.startswith('8'): continue
        tels.add(full)
#
    if not tels:
        try:
            r2=requests.get(base.rstrip('/')+'/contact',headers=UA,proxies=P,timeout=10)
            for a,b in HK_TEL.findall(html.unescape(r2.text)):
                full=a+b
                if not full.startswith('8'): tels.add(full)
        except Exception: pass
    return base, sorted(tels)[:5]

queries=[
 "the region xx mfg ltdcompany xxxx",
 "the region xx mfg ltdcompany contactphone",
 "Region metal manufacturer company official website contact",
 "the region xx ltdcompany contactxx",
 "Region electronics manufacturer contact us phone",
]
urls=[]
for q in queries:
    us=get_official(search(q))
    print(f"[{q[:24]}] -> {len(us)} xx")
    urls+=us
urls=list(dict.fromkeys(urls))
print(f"\nx {len(urls)} xxxx，xxxx:")
hit=0; total=0
with ThreadPoolExecutor(max_workers=6) as ex:
    for f in as_completed([ex.submit(fetch_tel,u) for u in urls[:24]]):
        base,tels=f.result(); total+=1
        if tels: hit+=1
        print(f"  [{'OK' if tels else '--'}] {base[:52]} -> {tels}")
print(f"\nxx: {hit}/{total} xxxxthe regionxx")
