# -*- coding: utf-8 -*-
"""xxxxxxx：xxsourcexxxxxxx，xxxxxxxxxx。"""
import csv, sys, os, collections
sys.path.insert(0, '.')
from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history
from apply_human_review4_20261202 import load_removed_names
from suppression_filter import build_suppression, phone8
from rescreen_delivery_20261202 import classify, company_key
from _human2_bad_names import norm
from sensitive_filter import sensitive_hit
from _v6_remove_list import hit_reason as v6
from _v5_remove_list import hit_reason as v5
from _v4_remove_list import hit_reason as v4
from _v3_added_bad import is_added_bad
from apply_human_review3_20261202 import v3_residual

cur = list(csv.DictReader(open('../20261202_10000.csv', encoding='utf-8-sig')))
curp = {phone8(x.get('phone', '')) for x in cur}
curn = {company_key(x.get('companyxx', '')) for x in cur}
hist = load_history()
sup = build_suppression()
rem = load_removed_names()
pool = list(csv.DictReader(open('data/rg_contacts_backup.csv', encoding='utf-8-sig')))
st = collections.Counter()
hard_samples, pass_samples = [], []
for r in pool:
    if (r.get('datasource') or '').strip() not in CLEAN_SRC:
        continue
    n = norm(r.get('companyxx', ''))
    p8 = phone8(r.get('phone', ''))
    if p8 in curp or p8 in hist:
        st['xx/xxx'] += 1
        continue
    if n in rem or company_key(n) in curn:
        st['xxxx/xx'] += 1
        continue
    if BAD_NAME.search(n):
        st['BAD_NAME'] += 1
        continue
    if v3_residual(n) or is_added_bad(n) or v4(n) or v5(n) or v6(n):
        st['xxxx'] += 1
        continue
    if sensitive_hit(n, r.get('xx', '')):
        st['xx'] += 1
        continue
    h = classify(r, set(), set(), sup)
    if h:
        st['xxx:' + h[0]] += 1
        if len(hard_samples) < 60:
            hard_samples.append((n, r.get('xx'), h[0], h[1] if len(h) > 1 else ''))
        continue
    st['xxx'] += 1
    pass_samples.append((n, r.get('xx')))

print('xx', st.most_common())
print()
print('=== xxxxxxx ===')
for x in hard_samples:
    print('|'.join(str(y)[:60] for y in x))
print()
print('=== xxx %d x ===' % len(pass_samples))
for n, c in pass_samples[:80]:
    print(c, '|', n)
