# -*- coding: utf-8 -*-
"""xxxx：x V6 xxxxxxxxxxxxxxxxxxx。"""
import csv, sys, os
sys.path.insert(0, '.')
from _v6_add_whitelist import V6_REAL_ADD
from _human2_bad_names import norm
from suppression_filter import phone8
from apply_human_review2_20261202 import load_history

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
cur = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
cur_n = {norm(r.get('companyxx', '')) for r in cur}
cur_p = {phone8(r.get('phone', '')) for r in cur}
hist = load_history()

pool = list(csv.DictReader(open('data/rg_contacts_backup.csv', encoding='utf-8-sig')))
left = []
for r in pool:
    n = norm(r.get('companyxx', ''))
    if n not in V6_REAL_ADD:
        continue
    if n in cur_n:
        continue
    p8 = phone8(r.get('phone', ''))
    if p8 in cur_p or p8 in hist:
        continue
    left.append((r.get('xx'), n, r.get('phone')))
print('V6xxxx %d | xxxxx %d' % (len(V6_REAL_ADD), len(left)))
for c, n, p in left:
    print('%s | %s | %s' % (c, n, p))
