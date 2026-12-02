#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""深挖 B2B 源：电话是否绑定公司名 / 是否有可翻页的香港供应商列表页。只读。"""
import re, sys, html, requests
sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36",
      "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"}
P = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
PH = re.compile(r"(?:\+?852[\s\-]*)?[2-9]\d{3}[\s\-]?\d{4}")

def ctx(h, n=6):
    out=[]
    for m in list(PH.finditer(h))[:n]:
        seg=re.sub(r"<[^>]+>"," ",h[max(0,m.start()-200):m.end()+80])
        seg=re.sub(r"\s+"," ",seg).strip()
        out.append(seg[-180:])
    return out

print("="*72)
print("1) made-in-china 首页电话上下文")
print("="*72)
r=requests.get("https://www.made-in-china.com/",headers=UA,timeout=20)
h=html.unescape(r.text)
for c in ctx(h): print("  ",c)
# 香港供应商入口
print("  香港相关链:",[x[:80] for x in set(re.findall(r'href=["\']([^"\']*(?:hongkong|hong-kong|hk)[^"\']*)["\']',h,re.I))][:8])

print()
print("="*72)
print("2) europages 香港企业搜索页")
print("="*72)
urls=[
 "https://www.europages.co.uk/companies/hong%20kong.html",
 "https://www.europages.co.uk/en/hong-kong/business-directory.html",
 "https://www.europages.com.hk/companies/hong%20kong.html",
]
for u in urls:
    try:
        r=requests.get(u,headers=UA,proxies=P,timeout=25)
        h=html.unescape(r.text)
        print(f"  {u[:60]} -> {r.status_code} len={len(r.text)} phones={len(PH.findall(h))} final={r.url[:55]}")
        for c in ctx(h,3): print("      ",c)
    except Exception as e: print("  ERR",type(e).__name__,str(e)[:50])

print()
print("="*72)
print("3) 360搜索：电话是否绑定公司名")
print("="*72)
from urllib.parse import quote
q="https://www.so.com/s?q="+quote('香港 五金制造 有限公司 电话 00852')
r=requests.get(q,headers=UA,timeout=15)
h=html.unescape(r.text)
# 去掉script/style后再找电话
h2=re.sub(r'<script.*?</script>','',h,flags=re.S|re.I)
h2=re.sub(r'<style.*?</style>','',h2,flags=re.S|re.I)
print("  清洗后电话数:",len(PH.findall(h2)))
for c in ctx(h2,10): print("  ",c)
