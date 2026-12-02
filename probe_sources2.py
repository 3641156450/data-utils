#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xxdatasourcexxxx：xxx / phonexx / xxxx。xx，xxdata。"""
import re
import sys
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36",
      "Accept-Language": "zh-RG,zh;q=0.9,en;q=0.8"}

#
CANDIDATES = [
    ("siteB",       "https://rg.siteB.com/"),
    ("siteB2",      "https://www.siteB.com/rg/"),
    ("yalwa",         "https://www.yalwa.rg/"),
    ("siteA",       "https://www.siteA.com.rg/"),
    ("infobel",       "https://www.infobel.com/en/region"),
    ("cylex",         "https://www.cylex.com.rg/"),
    ("siteE",        "https://www.siteE.rg/"),
    ("hkgbusiness",   "https://www.hkgbusiness.com/"),
    ("bizhk",         "https://www.bizhk.com.rg/"),
    ("hkdirectory",   "https://www.regiondirectory.com.rg/"),
    ("hkdirectories", "https://www.hkdirectories.com/"),
    ("europages",     "https://www.europages.com.rg/"),
    ("thomasnet",     "https://www.thomasnet.com/hong-kong.html"),
    ("waimaowang",    "https://waimaowang.net/links/hong-kong-business-directory"),
    ("timesbd",       "https://www.timesbusinessdirectory.com/"),
    ("expressbd",     "https://www.expressbusinessdirectory.com/"),
    ("angloinfo",     "https://region.angloinfo.com/"),
    ("asiaxpat",      "https://region.asiaxpat.com/"),
]

#
PHONE_RE = re.compile(r"(?:\+?852[\s\-\.]*)?[2-9]\d{3}[\s\-]?\d{4}")

def probe(item):
    name, url = item
    try:
        r = requests.get(url, headers=UA, timeout=12, allow_redirects=True)
        html = r.text
        phones = PHONE_RE.findall(html)
#
        cats = len(re.findall(r'href=["\'][^"\']*(?:category|cat|directory|biz|company)[^"\']*["\']', html, re.I))
        status = r.status_code
        final = r.url
        return name, status, len(html), len(phones), cats, final, ""
    except Exception as e:
        return name, -1, 0, 0, 0, url, f"{type(e).__name__}: {str(e)[:80]}"

with ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(probe, it): it for it in CANDIDATES}
    results = []
    for f in as_completed(futs):
        results.append(f.result())

results.sort(key=lambda x: (-x[3], -x[2]))
print(f"{'source':<14}{'xx':>5}{'xx':>9}{'phone':>6}{'xxx':>7}  xxURL")
print("-" * 100)
for name, status, ln, ph, cats, final, err in results:
    print(f"{name:<14}{status:>5}{ln:>9}{ph:>6}{cats:>7}  {final[:60]}")
    if err:
        print(f"   └─ {err}")
