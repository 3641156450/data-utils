#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Nuxt devalue 解引用 + europages 公司记录提取。可复用模块。"""
import re, json

def unflatten(arr):
    """Nuxt devalue: 数组里的整数是引用索引，'True'/'False'/'null'是字面量。"""
    seen = {}
    def deref(i):
        if i in seen: return seen[i]
        v = arr[i]
        # 防止循环：先占位
        if isinstance(v, int) and i == v:
            return None
        if isinstance(v, str):
            if v == "True": out = True
            elif v == "False": out = False
            elif v == "null" or v == "undefined": out = None
            else: out = v
            seen[i] = out
            return out
        if isinstance(v, list):
            if len(v) and isinstance(v[0], str) and v[0] in ("ShallowReactive","Reactive","Ref","shallowRef"):
                # 包装类型，取第二个元素
                out = deref(v[1]) if len(v)>1 else None
                seen[i]=out; return out
            out = []
            seen[i] = out
            for x in v:
                out.append(deref(x) if isinstance(x,int) and 0<=x<len(arr) else x)
            return out
        if isinstance(v, dict):
            out = {}
            seen[i] = out
            for k,val in v.items():
                out[k] = deref(val) if isinstance(val,int) and 0<=val<len(arr) else val
            return out
        seen[i]=v; return v
    return deref(0)

def parse_page(raw):
    m = re.search(r'<script type="application/json"[^>]*>(.*?)</script>', raw, re.S)
    if not m: return [], 0
    arr = json.loads(m.group(1))
    root = unflatten(arr)
    # root = {data, state, once}; 公司记录在 state 里，递归找含 phoneNumber 的 dict
    companies = []
    def walk(o):
        if isinstance(o, dict):
            if "phoneNumber" in o and ("name" in o or "companyId" in o):
                companies.append(o)
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(root)
    # 去重
    uniq = {}
    for c in companies:
        key = str(c.get("companyId") or c.get("id") or c.get("name"))
        uniq[key] = c
    return list(uniq.values()), len(companies)

if __name__ == "__main__":
    import sys, requests
    sys.stdout.reconfigure(encoding="utf-8")
    UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36"}
    P={"http":"http://127.0.0.1:7890","https":"http://127.0.0.1:7890"}
    raw=requests.get("https://www.europages.co.uk/companies/hong%20kong.html",headers=UA,proxies=P,timeout=30).text
    comps,raw_n=parse_page(raw)
    print("原始节点",raw_n,"去重后公司",len(comps))
    for c in comps[:25]:
        print(" name:",repr(c.get("name")),"\n   phone:",repr(c.get("phoneNumber")),
              "| city:",repr(c.get("city")),"\n   addr:",repr(c.get("street")),
              "| country:",repr(c.get("countryCode")),
              "| desc:",repr(str(c.get("description"))[:60]))
