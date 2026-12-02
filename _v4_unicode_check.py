# -*- coding: utf-8 -*-
"""xxxxxxxxcompanyxxx \\uXXXX xxxxxxx。"""
import csv, os, re, sys
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
sys.path.insert(0, BASE)
from _human2_bad_names import norm

p = os.path.join(OUT, '20261202_10000.csv')
with open(p, encoding='utf-8-sig', newline='') as f:
    rows = list(csv.DictReader(f))
found = [(i, r) for i, r in enumerate(rows, 1) if '\\u' in r.get('companyxx', '')]
print('xxx %d x' % len(found))
for i, r in found:
    print('%5d | x=%s | x=%s | %s | %s | %s' % (
        i, r.get('companyxx', ''), norm(r.get('companyxx', '')),
        r.get('phone', ''), r.get('datasource', ''), r.get('xsourcexx', '')[:70]))
