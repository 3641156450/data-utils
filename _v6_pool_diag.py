# -*- coding: utf-8 -*-
r"""第六轮补量池诊断：看全类别干净源在严格过滤后还剩什么。"""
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
cur_names = {norm(r.get('公司名稱', '')) for r in cur}
cur_phones = {phone8(r.get('電話', '')) for r in cur}
hist = load_history()
sup = build_suppression()
rem = load_removed_names() | cur_names
pool = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_backup.csv'), encoding='utf-8-sig')))

cnt = Counter()
sample = defaultdict(list)
passed = []
for r in pool:
    if (r.get('數據源') or '').strip() not in CLEAN_SRC:
        continue
    n = norm(r.get('公司名稱', ''))
    cat = (r.get('類別') or '').strip()
    p8 = phone8(r.get('電話', ''))
    if p8 in cur_phones or p8 in hist:
        cnt['已在交付/历史'] += 1
        continue
    if n in rem:
        cnt['历史被剔/同名'] += 1
        continue
    if BAD_NAME.search(n):
        cnt['BAD_NAME'] += 1
        continue
    if bad_reason(n) or v3_residual(n) or is_added_bad(n) or v4(n) or v5(n) or v6(n):
        cnt['尺子命中'] += 1
        continue
    if classify(r, set(), set(), sup):
        cnt['硬规则'] += 1
        continue
    cnt['通过'] += 1
    passed.append((cat, n, r.get('數據源', '')))
    if len(sample[cat]) < 12:
        sample[cat].append(n)

print('过滤计数', dict(cnt))
print('通过总数', len(passed))
for cat in sorted(sample):
    print('\n== %s (%d 样例) ==' % (cat, len(sample[cat])))
    print(' | '.join(sample[cat]))

out = os.path.join(OUT, '_v6_pool_passed.csv')
with open(out, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['类别', '公司名', '来源'])
    w.writerows(passed)
print('\n->', out)
