#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xx europages the regionxxxxx：companyx+phonexx、xx、xx。xx。"""
import re, sys, html, json, requests
from bs4 import BeautifulSoup
sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}
P = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
PH = re.compile(r"(?:\+?852[\s\-\.]*)?[2-9]\d{3}[\s\-]?\d{4}")

url="https://www.europages.co.uk/companies/hong%20kong.html"
r=requests.get(url,headers=UA,proxies=P,timeout=30)
raw=r.text
h=html.unescape(raw)
print("status",r.status_code,"len",len(raw),"phones",len(PH.findall(h)))

#
m=re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',raw,re.S)
if m:
    print("xx __NEXT_DATA__, len",len(m.group(1)))
    try:
        d=json.loads(m.group(1))
        print("  top keys:",list(d.keys()))
        s=json.dumps(d,ensure_ascii=False)
        print("  +852xx:",s.count("852"),"| 'phone':",s.count('"phone"'))
    except Exception as e: print("  json err",e)
else:
    print("x __NEXT_DATA__")

#
h2=re.sub(r'<style.*?</style>','',h,flags=re.S|re.I)
h2=re.sub(r'<script.*?</script>','',h2,flags=re.S|re.I)
print("\n--- phonexxx（cleanx，x12）---")
for mm in list(PH.finditer(h2))[:12]:
    seg=re.sub(r'<[^>]+>',' ',h2[max(0,mm.start()-250):mm.end()+60])
    seg=re.sub(r'\s+',' ',seg).strip()
    print("  ",mm.group(),"|",seg[-200:])

#
soup=BeautifulSoup(h2,"lxml")
tels=soup.select('a[href^="tel:"]')
print("\ntel:xxx",len(tels))
for t in tels[:10]:
    print("  ",t.get('href'),"|",t.get_text(" ",strip=True)[:40])

#
print("\n--- xx ---")
for pat in [r'"total[^"]*":\s*(\d+)', r'(\d[\d,]*)\s*companies', r'page[^"]*count[^"]*":(\d+)', r'"nbResults":(\d+)']:
    print("  ",pat,"->",re.findall(pat,h,re.I)[:6])
#
pages=set(re.findall(r'href=["\']([^"\']*hong%20kong[^"\']*page[^"\']*)["\']',raw,re.I))
print("  xxxxx:",list(pages)[:8])
