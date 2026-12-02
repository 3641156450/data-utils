#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""免费源第三轮探测：infobel实业页(新IP) / 中文搜索引擎摘要 / 垂直B2B。只读。"""
import re, sys, time, requests
from urllib.parse import quote
sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36",
      "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"}
P = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
PH = re.compile(r"(?:\+?852[\s\-]*)?[2-9]\d{3}[\s\-]?\d{4}")

print("="*70)
print("方向A: infobel 实业分类页（新出口IP + 慢速 + 会话cookie）")
print("="*70)
s = requests.Session()
try:
    r0 = s.get("https://www.infobel.com/en/hongkong", headers=UA, proxies=P, timeout=25)
    print("首页:", r0.status_code, len(r0.text), r0.url[:70])
    time.sleep(2)
    for url in ["https://www.infobel.com/en/hongkong/business/150000/industrial_production_supplies",
                "https://www.infobel.com/en/hongkong/business/150200/industrial_production_supplies_metallurgy"]:
        time.sleep(2)
        h = dict(UA); h["Referer"]="https://www.infobel.com/en/hongkong"
        r = s.get(url, headers=h, proxies=P, timeout=25)
        print("实业页:", r.status_code, len(r.text), "| final:", r.url[:70],
              "| 电话:", len(PH.findall(r.text)))
except Exception as e:
    print("infobel ERR", type(e).__name__, str(e)[:80])

print()
print("="*70)
print("方向B: 中文搜索引擎摘要直提电话（香港+行业+电话）")
print("="*70)
queries = [
    ("baidu", "https://www.baidu.com/s?wd=" + quote("香港 五金制造 有限公司 电话 852")),
    ("sogou", "https://www.sogou.com/web?query=" + quote("香港 印刷厂 有限公司 电话")),
    ("so360", "https://www.so.com/s?q=" + quote("香港 塑胶制造 公司 电话 00852")),
]
for name, url in queries:
    for mode, px in [("直连", None), ("代理", P)]:
        try:
            r = requests.get(url, headers=UA, proxies=px, timeout=15)
            phones = PH.findall(r.text)
            print(f"{name:<6}{mode} {r.status_code} len={len(r.text)} 电话={len(phones)} 样例={phones[:6]}")
        except Exception as e:
            print(f"{name:<6}{mode} ERR {type(e).__name__}: {str(e)[:50]}")

print()
print("="*70)
print("方向C: 垂直B2B平台香港供应商频道")
print("="*70)
b2b = [
    ("made-in-china", "https://www.made-in-china.com/"),
    ("globalsources", "https://www.globalsources.com/"),
    ("hc360", "https://www.hc360.com/"),
    ("tradekey", "https://www.tradekey.com/"),
    ("europages", "https://www.europages.co.uk/"),
    ("alibaba-hk", "https://www.alibaba.com/"),
]
for name, url in b2b:
    for mode, px in [("直连", None), ("代理", P)]:
        try:
            r = requests.get(url, headers=UA, proxies=px, timeout=12)
            print(f"{name:<15}{mode} {r.status_code} len={len(r.text)} 电话={len(PH.findall(r.text))} final={r.url[:45]}")
        except Exception as e:
            print(f"{name:<15}{mode} ERR {type(e).__name__}")
