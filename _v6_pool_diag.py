# -*- coding: utf-8 -*-
r"""xxxxxxxx：xxxxxxsourcexxxxxxxxxx。"""
import csv
import os
import sys
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))

from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history
from apply_human_review4_20261202 import load_removed_names
from suppression_filter import build_suppression, phone8
from rescreen_delivery_20261202 import classify, company_key
from _human2_bad_names import bad_reason, norm
from _v6_remove_list import hit_reason as v6
from _v5_remove_list import hit_reason as v5
from _v4_remove_list import hit_reason as v4
from _v3_added_bad import is_added_bad
from apply_human_review3_20261202 import v3_residual

cur = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
cur_names = {norm(r.get('companyxx', '')) for r in cur}
cur_phones = {phone8(r.get('phone', '')) for r in cur}
hist = load_history()
sup = build_suppression()
rem = load_removed_names() | cur_names
pool = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_backup.csv'), encoding='utf-8-sig')))

cnt = Counter()
sample = defaultdict(list)
passed = []
for r in pool:
    if (r.get('datasource') or '').strip() not in CLEAN_SRC:
        continue
    n = norm(r.get('companyxx', ''))
    cat = (r.get('xx') or '').strip()
    p8 = phone8(r.get('phone', ''))
    if p8 in cur_phones or p8 in hist:
        cnt['xxxx/xx'] += 1
        continue
    if n in rem:
        cnt['xxxx/xx'] += 1
        continue
    if BAD_NAME.search(n):
        cnt['BAD_NAME'] += 1
        continue
    if bad_reason(n) or v3_residual(n) or is_added_bad(n) or v4(n) or v5(n) or v6(n):
        cnt['xxxx'] += 1
        continue
    if classify(r, set(), set(), sup):
        cnt['xxx'] += 1
        continue
    cnt['xx'] += 1
    passed.append((cat, n, r.get('datasource', '')))
    if len(sample[cat]) < 12:
        sample[cat].append(n)

print('xxxx', dict(cnt))
print('xxxx', len(passed))
for cat in sorted(sample):
    print('\n== %s (%d xx) ==' % (cat, len(sample[cat])))
    print(' | '.join(sample[cat]))

out = os.path.join(OUT, '_v6_pool_passed.csv')
with open(out, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['xx', 'companyx', 'xsource'])
    w.writerows(passed)
print('\n->', out)
