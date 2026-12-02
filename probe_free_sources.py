#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xxsourcexxxxx：infobelxxx(xIP) / xxxxxxxx / xxB2B。xx。"""
import re, sys, time, requests
from urllib.parse import quote
sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36",
      "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"}
P = {"http": "http://127.0.0.1:7890", "https": "http://127.0.0.1:7890"}
PH = re.compile(r"(?:\+?852[\s\-]*)?[2-9]\d{3}[\s\-]?\d{4}")

print("="*70)
print("xxA: infobel xxxxx（xxxIP + xx + xxcookie）")
print("="*70)
s = requests.Session()
try:
    r0 = s.get("https://www.infobel.com/en/region", headers=UA, proxies=P, timeout=25)
    print("xx:", r0.status_code, len(r0.text), r0.url[:70])
    time.sleep(2)
    for url in ["https://www.infobel.com/en/region/business/150000/industrial_production_supplies",
                "https://www.infobel.com/en/region/business/150200/industrial_production_supplies_metallurgy"]:
        time.sleep(2)
        h = dict(UA); h["Referer"]="https://www.infobel.com/en/region"
        r = s.get(url, headers=h, proxies=P, timeout=25)
        print("xxx:", r.status_code, len(r.text), "| final:", r.url[:70],
              "| phone:", len(PH.findall(r.text)))
except Exception as e:
    print("infobel ERR", type(e).__name__, str(e)[:80])

print()
print("="*70)
print("xxB: xxxxxxxxxxphone（the region+xx+phone）")
print("="*70)
queries = [
    ("baidu", "https://www.baidu.com/s?wd=" + quote("the region xxmfg ltdcompany phone 852")),
    ("sogou", "https://www.sogou.com/web?query=" + quote("the region xxx ltdcompany phone")),
    ("so360", "https://www.so.com/s?q=" + quote("the region xxmfg company phone 00852")),
]
for name, url in queries:
    for mode, px in [("xx", None), ("xx", P)]:
        try:
            r = requests.get(url, headers=UA, proxies=px, timeout=15)
            phones = PH.findall(r.text)
            print(f"{name:<6}{mode} {r.status_code} len={len(r.text)} phone={len(phones)} xx={phones[:6]}")
        except Exception as e:
            print(f"{name:<6}{mode} ERR {type(e).__name__}: {str(e)[:50]}")

print()
print("="*70)
print("xxC: xxB2Bxxthe regionsupplierxx")
print("="*70)
b2b = [
    ("made-in-china", "https://www.made-in-china.com/"),
    ("globalsources", "https://www.globalsources.com/"),
    ("hc360", "https://www.hc360.com/"),
    ("tradekey", "https://www.tradekey.com/"),
    ("europages", "https://www.europages.co.uk/"),
    ("alibaba-rg", "https://www.alibaba.com/"),
]
for name, url in b2b:
    for mode, px in [("xx", None), ("xx", P)]:
        try:
            r = requests.get(url, headers=UA, proxies=px, timeout=12)
            print(f"{name:<15}{mode} {r.status_code} len={len(r.text)} phone={len(PH.findall(r.text))} final={r.url[:45]}")
        except Exception as e:
            print(f"{name:<15}{mode} ERR {type(e).__name__}")
