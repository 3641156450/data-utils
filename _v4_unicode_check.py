# -*- coding: utf-8 -*-
"""列出当前交付件中公司名仍为 \\uXXXX 转义形式的条目。"""
import csv, os, re, sys
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
sys.path.insert(0, BASE)
from _human2_bad_names import norm

p = os.path.join(OUT, '20261202_10000.csv')
with open(p, encoding='utf-8-sig', newline='') as f:
    rows = list(csv.DictReader(f))
found = [(i, r) for i, r in enumerate(rows, 1) if '\\u' in r.get('公司名稱', '')]
print('转义名 %d 条' % len(found))
for i, r in found:
    print('%5d | 原=%s | 解=%s | %s | %s | %s' % (
        i, r.get('公司名稱', ''), norm(r.get('公司名稱', '')),
        r.get('電話', ''), r.get('數據源', ''), r.get('來源鏈接', '')[:70]))
