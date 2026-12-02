#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解析 europages 内联JSON，提取公司名+电话。只读。"""
import re, sys, json, requests
sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36"}
P = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
url="https://www.europages.co.uk/companies/hong%20kong.html"
raw=requests.get(url,headers=UA,proxies=P,timeout=30).text
m=re.search(r'<script type="application/json"[^>]*>(.*?)</script>',raw,re.S)
data=json.loads(m.group(1))
print("JSON顶层type:",type(data).__name__,"len",len(data) if hasattr(data,'__len__') else '?')
print("前20项:",[str(x)[:40] for x in data[:20]])

# 递归找含 phone 的字典
found=[]
def walk(o,path=""):
    if isinstance(o,dict):
        keys=set(o.keys())
        if any('phone' in k.lower() for k in keys) or ('name' in keys and any('tel' in k.lower() for k in keys)):
            found.append((path,o))
        for k,v in o.items(): walk(v,path+"/"+str(k))
    elif isinstance(o,list):
        for i,v in enumerate(o): walk(v,f"{path}[{i}]")
walk(data)
print("含phone的节点数:",len(found))
for p,o in found[:3]:
    print("\nPATH",p[:120])
    print("  ",{k:v for k,v in o.items() if not isinstance(v,(dict,list))})

# 若没直接phone，找公司名节点
if not found:
    named=[]
    def walk2(o,path=""):
        if isinstance(o,dict):
            for k,v in o.items():
                if k.lower() in ('name','companyName','company_name') and isinstance(v,str) and len(v)>3:
                    named.append((path+"/"+k,v,o))
                walk2(v,path+"/"+str(k))
        elif isinstance(o,list):
            for i,v in enumerate(o): walk2(v,f"{path}[{i}]")
    walk2(data)
    print("\n公司名节点数:",len(named))
    for p,v,o in named[:10]:
        print("  ",v[:60],"| 同级keys:",[k for k in o.keys()][:12])
