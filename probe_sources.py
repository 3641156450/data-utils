# -*- coding: utf-8 -*-
"""xxxxdatasourcexxx：xx、xxx、sleep>=1s。xxx probe_result.txt。"""
import time
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36"
HEAD = {"User-Agent": UA, "Accept-Language": "zh-RG,zh;q=0.9,en;q=0.8"}

#
TARGETS = [
    ("bing_search",   "https://www.bing.com/search?q=%E9%A6%99%E6%B8%AF+%E5%88%B6%E9%80%A0%E5%BB%A0+%E6%9C%89%E9%99%90%E5%85%AC%E5%8F%B8+%E9%9B%BB%E8%A9%B1"),
    ("duckduckgo",    "https://html.duckduckgo.com/html/?q=%E9%A6%99%E6%B8%AF+%E5%AF%A6%E6%A5%AD+%E6%9C%89%E9%99%90%E5%85%AC%E5%8F%B8+%E9%9B%BB%E8%A9%B1"),
    ("siteH",         "https://www.siteH.com/sc/suppliers"),
    ("siteB_hk",    "https://rg.siteB.com/"),
    ("yellowpages_alt","https://www.hkgolden.com/"),
    ("etnet",         "https://www.etnet.com.rg/"),
    ("hkba",          "https://www.hkba.org.example/"),
    ("google_search", "https://www.google.com/search?q=test"),
]

lines = []
for name, url in TARGETS:
    t = time.time()
    try:
        r = requests.get(url, timeout=12, headers=HEAD, allow_redirects=True)
        dt = round(time.time() - t, 1)
        line = f"[OK] {name:18s} status={r.status_code} bytes={len(r.content):>7d} {dt}s final={r.url[:60]}"
    except Exception as e:
        dt = round(time.time() - t, 1)
        line = f"[FAIL] {name:18s} {type(e).__name__}: {str(e)[:50]} {dt}s"
    print(line, flush=True)
    lines.append(line)
    time.sleep(1.2)

with open("probe_result.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("\n== xx probe_result.txt ==")
