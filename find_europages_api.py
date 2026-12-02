#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""找 europages 搜索结果的数据来源（内联JSON / API）。只读。"""
import re, sys, requests
sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36"}
P = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
url="https://www.europages.co.uk/companies/hong%20kong.html"
raw=requests.get(url,headers=UA,proxies=P,timeout=30).text
print("len",len(raw))

# 1) 各类内联数据结构
for tag in [r'<script type="application/json"[^>]*>(.*?)</script>',
            r'window\.__NUXT__\s*=\s*(.*?);</script>',
            r'<script id="__NUXT_DATA__"[^>]*>(.*?)</script>']:
    ms=re.findall(tag,raw,re.S)
    print("tag",tag[:40],"->",len(ms),"块",[len(x) for x in ms[:3]])

# 2) 公司名线索：找 " Hong Kong" 附近文本 & 已知公司卡片class
for kw in ['companyName','company-name','supplier','result-list','search-results','"name"','Hong Kong Limited','Co., Ltd']:
    print(kw,"->",raw.count(kw))

# 3) API endpoint 线索
apis=set(re.findall(r'["\'](/[^"\']*(?:api|search|companies|company)[^"\']*)["\']',raw,re.I))
apis=[a for a in apis if len(a)<120 and not a.endswith(('.js','.css','.png','.svg','.woff'))]
print("\n候选API路径:")
for a in sorted(apis)[:30]: print("  ",a)

# 4) 完整域名API
hosts=set(re.findall(r'https?://[a-z0-9.\-]+/(?:api|search)[^"\'\s<]*',raw,re.I))
print("\n完整API URL:")
for a in sorted(hosts)[:20]: print("  ",a[:120])

# 5) _nuxt JS 文件（可能含 API base）
js=set(re.findall(r'(https?://[^"\']+/_nuxt/[^"\']+\.js)',raw))
print("\nnuxt JS文件数:",len(js))
for j in sorted(js)[:5]: print("  ",j[:110])
