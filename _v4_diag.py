# -*- coding: utf-8 -*-
"""xxxxxxxxx：xxxxxxxx + xxxxxx + xxsourcexxxxx。"""
import csv, os, sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))
DATA = os.path.join(BASE, 'data')

from _human2_bad_names import norm
from _v4_remove_list import V4_REMOVE, V4_KEEP, hit_reason
from apply_human_review2_20261202 import load_history, CLEAN_SRC, SAFE_CAT, BAD_NAME
from suppression_filter import phone8

CURRENT = os.path.join(OUT, '20261202_10000.csv')
POOL = os.path.join(DATA, 'rg_contacts_backup.csv')

head = None
with open(CURRENT, encoding='utf-8-sig', newline='') as f:
    rd = csv.DictReader(f)
    head = rd.fieldnames
    rows = list(rd)

hit, keep_hit = [], []
for i, r in enumerate(rows, 1):
    n = norm(r.get('companyxx', ''))
    why = hit_reason(n)
    if why:
        hit.append((i, r, why))
    for k in V4_KEEP:
        if norm(k) in n and n != norm(k):
            keep_hit.append((i, r, k))

print('xxx %d | xx %d | xxxxxxx %d' % (len(rows), len(hit), len(keep_hit)))
print('=' * 90)
for i, r, why in hit:
    print('%5d | %-12s | %s | %s | %s | %s' % (
        i, why, norm(r.get('companyxx', '')), r.get('phone', ''),
        r.get('xx', ''), r.get('datasource', '')))
print('=' * 90)
print('xxxxxxxxx:')
for k in V4_KEEP:
    found = [(i, r) for i, r in enumerate(rows, 1) if norm(k) == norm(r.get('companyxx', ''))]
    if found:
        for i, r in found:
            print('  %5d | %s | %s' % (i, norm(r.get('companyxx', '')), r.get('xx', '')))

#
hist = load_history()
seen_p = {phone8(r.get('phone', '')) for r in rows}
EXT_CAT = SAFE_CAT | {'xxxx', 'xxxx', 'xxxx', 'xxxx'}
pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
cand = [r for r in pool
        if (r.get('datasource') or '').strip() in CLEAN_SRC
        and (r.get('xx') or '').strip() in EXT_CAT
        and not BAD_NAME.search(r.get('companyxx', ''))
        and phone8(r.get('phone', '')) not in seen_p
        and phone8(r.get('phone', '')) not in hist]
print('=' * 90)
print('xxxxfilterxx %d | xsource %s' % (
    len(cand), dict(Counter((r.get('datasource') or '').strip() for r in cand))))
print('xx %s' % dict(Counter((r.get('xx') or '').strip() for r in cand)))
