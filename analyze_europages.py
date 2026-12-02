#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""深挖 europages 香港目录页结构：公司名+电话配对、分页、行业。只读。"""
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

# 1) 找 __NEXT_DATA__ / JSON 数据
m=re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>',raw,re.S)
if m:
    print("找到 __NEXT_DATA__, len",len(m.group(1)))
    try:
        d=json.loads(m.group(1))
        print("  top keys:",list(d.keys()))
        s=json.dumps(d,ensure_ascii=False)
        print("  +852出现:",s.count("852"),"| 'phone':",s.count('"phone"'))
    except Exception as e: print("  json err",e)
else:
    print("无 __NEXT_DATA__")

# 2) 电话上下文（清洗CSS后）
h2=re.sub(r'<style.*?</style>','',h,flags=re.S|re.I)
h2=re.sub(r'<script.*?</script>','',h2,flags=re.S|re.I)
print("\n--- 电话上下文（清洗后，前12）---")
for mm in list(PH.finditer(h2))[:12]:
    seg=re.sub(r'<[^>]+>',' ',h2[max(0,mm.start()-250):mm.end()+60])
    seg=re.sub(r'\s+',' ',seg).strip()
    print("  ",mm.group(),"|",seg[-200:])

# 3) tel: 链接
soup=BeautifulSoup(h2,"lxml")
tels=soup.select('a[href^="tel:"]')
print("\ntel:链接数",len(tels))
for t in tels[:10]:
    print("  ",t.get('href'),"|",t.get_text(" ",strip=True)[:40])

# 4) 分页信息
print("\n--- 分页 ---")
for pat in [r'"total[^"]*":\s*(\d+)', r'(\d[\d,]*)\s*companies', r'page[^"]*count[^"]*":(\d+)', r'"nbResults":(\d+)']:
    print("  ",pat,"->",re.findall(pat,h,re.I)[:6])
# 分页链接
pages=set(re.findall(r'href=["\']([^"\']*hong%20kong[^"\']*page[^"\']*)["\']',raw,re.I))
print("  分页链样例:",list(pages)[:8])
