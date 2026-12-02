#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""官网抓取产能验证 v2：解码 Bing ck/a 跳转 -> 官网 contact 页固话。只读。"""
import re, sys, html, base64, requests
from urllib.parse import quote, urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.stdout.reconfigure(encoding="utf-8")
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36",
    "Accept-Language":"zh-HK,zh;q=0.9,en;q=0.8"}
P={"http":"http://127.0.0.1:7890","https":"http://127.0.0.1:7890"}
HK_TEL=re.compile(r"(?:\+?852[\s\-\.]*)?([2-69]\d{3})[\s\-]?(\d{4})")
BLACK=('bing.com','yelo.hk','yp.com.hk','mingluji','openrice','google.','so.com','baidu','sogou','zhihu','baike','discoverhongkong','tripadvisor','facebook','youtube','instagram','linkedin','alibaba','made-in-china')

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
    # 也试 /contact
    if not tels:
        try:
            r2=requests.get(base.rstrip('/')+'/contact',headers=UA,proxies=P,timeout=10)
            for a,b in HK_TEL.findall(html.unescape(r2.text)):
                full=a+b
                if not full.startswith('8'): tels.add(full)
        except Exception: pass
    return base, sorted(tels)[:5]

queries=[
 "香港 五金 製造 有限公司 官方網站",
 "香港 塑膠 製造 有限公司 聯絡電話",
 "Hong Kong metal manufacturer company official website contact",
 "香港 印刷 有限公司 聯絡我們",
 "Hong Kong electronics manufacturer contact us phone",
]
urls=[]
for q in queries:
    us=get_official(search(q))
    print(f"[{q[:24]}] -> {len(us)} 官网")
    urls+=us
urls=list(dict.fromkeys(urls))
print(f"\n共 {len(urls)} 唯一官网，抓取验证:")
hit=0; total=0
with ThreadPoolExecutor(max_workers=6) as ex:
    for f in as_completed([ex.submit(fetch_tel,u) for u in urls[:24]]):
        base,tels=f.result(); total+=1
        if tels: hit+=1
        print(f"  [{'OK' if tels else '--'}] {base[:52]} -> {tels}")
print(f"\n产能: {hit}/{total} 官网抓到香港固话")
