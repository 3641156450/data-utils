#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""候选数据源批量探测：可达性 / 电话密度 / 分类结构。只读，不写数据。"""
import re
import sys
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.stdout.reconfigure(encoding="utf-8")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36",
      "Accept-Language": "zh-HK,zh;q=0.9,en;q=0.8"}

# 候选源（均不在 HR 新旧排除清单内）
CANDIDATES = [
    ("kompass",       "https://hk.kompass.com/"),
    ("kompass2",      "https://www.kompass.com/hk/"),
    ("yalwa",         "https://www.yalwa.hk/"),
    ("hotfrog",       "https://www.hotfrog.com.hk/"),
    ("infobel",       "https://www.infobel.com/en/hongkong"),
    ("cylex",         "https://www.cylex.com.hk/"),
    ("opendi",        "https://www.opendi.hk/"),
    ("hkgbusiness",   "https://www.hkgbusiness.com/"),
    ("bizhk",         "https://www.bizhk.com.hk/"),
    ("hkdirectory",   "https://www.hongkongdirectory.com.hk/"),
    ("hkdirectories", "https://www.hkdirectories.com/"),
    ("europages",     "https://www.europages.com.hk/"),
    ("thomasnet",     "https://www.thomasnet.com/hong-kong.html"),
    ("waimaowang",    "https://waimaowang.net/links/hong-kong-business-directory"),
    ("timesbd",       "https://www.timesbusinessdirectory.com/"),
    ("expressbd",     "https://www.expressbusinessdirectory.com/"),
    ("angloinfo",     "https://hongkong.angloinfo.com/"),
    ("asiaxpat",      "https://hongkong.asiaxpat.com/"),
]

# 香港电话模式（含 +852 / 00852 / 本地 8 位）
PHONE_RE = re.compile(r"(?:\+?852[\s\-\.]*)?[2-9]\d{3}[\s\-]?\d{4}")

def probe(item):
    name, url = item
    try:
        r = requests.get(url, headers=UA, timeout=12, allow_redirects=True)
        html = r.text
        phones = PHONE_RE.findall(html)
        # 检测分类链接密度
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
print(f"{'源':<14}{'状态':>5}{'页长':>9}{'电话':>6}{'分类链':>7}  最终URL")
print("-" * 100)
for name, status, ln, ph, cats, final, err in results:
    print(f"{name:<14}{status:>5}{ln:>9}{ph:>6}{cats:>7}  {final[:60]}")
    if err:
        print(f"   └─ {err}")
