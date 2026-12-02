# -*- coding: utf-8 -*-
"""终局补量：查 V6 人工实业白名单里还有多少没进当前交付件。"""
import csv, sys, os
sys.path.insert(0, '.')
from _v6_add_whitelist import V6_REAL_ADD
from _human2_bad_names import norm
from suppression_filter import phone8
from apply_human_review2_20261202 import load_history

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
cur = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
cur_n = {norm(r.get('公司名稱', '')) for r in cur}
cur_p = {phone8(r.get('電話', '')) for r in cur}
hist = load_history()

pool = list(csv.DictReader(open('data/hk_contacts_backup.csv', encoding='utf-8-sig')))
left = []
for r in pool:
    n = norm(r.get('公司名稱', ''))
    if n not in V6_REAL_ADD:
        continue
    if n in cur_n:
        continue
    p8 = phone8(r.get('電話', ''))
    if p8 in cur_p or p8 in hist:
        continue
    left.append((r.get('類別'), n, r.get('電話')))
print('V6白名单共 %d | 未用且干净 %d' % (len(V6_REAL_ADD), len(left)))
for c, n, p in left:
    print('%s | %s | %s' % (c, n, p))
