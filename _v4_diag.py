# -*- coding: utf-8 -*-
"""第四轮剔除清单诊断：列出所有命中条目 + 精确豁免条目 + 干净源补量池余量。"""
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
POOL = os.path.join(DATA, 'hk_contacts_backup.csv')

head = None
with open(CURRENT, encoding='utf-8-sig', newline='') as f:
    rd = csv.DictReader(f)
    head = rd.fieldnames
    rows = list(rd)

hit, keep_hit = [], []
for i, r in enumerate(rows, 1):
    n = norm(r.get('公司名稱', ''))
    why = hit_reason(n)
    if why:
        hit.append((i, r, why))
    for k in V4_KEEP:
        if norm(k) in n and n != norm(k):
            keep_hit.append((i, r, k))

print('总行数 %d | 命中 %d | 豁免包含式命中 %d' % (len(rows), len(hit), len(keep_hit)))
print('=' * 90)
for i, r, why in hit:
    print('%5d | %-12s | %s | %s | %s | %s' % (
        i, why, norm(r.get('公司名稱', '')), r.get('電話', ''),
        r.get('類別', ''), r.get('數據源', '')))
print('=' * 90)
print('豁免条目实际在表内:')
for k in V4_KEEP:
    found = [(i, r) for i, r in enumerate(rows, 1) if norm(k) == norm(r.get('公司名稱', ''))]
    if found:
        for i, r in found:
            print('  %5d | %s | %s' % (i, norm(r.get('公司名稱', '')), r.get('類別', '')))

# 补量池粗筛余量
hist = load_history()
seen_p = {phone8(r.get('電話', '')) for r in rows}
EXT_CAT = SAFE_CAT | {'商贸服务', '设计服务', '美容美发', '专业服务'}
pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
cand = [r for r in pool
        if (r.get('數據源') or '').strip() in CLEAN_SRC
        and (r.get('類別') or '').strip() in EXT_CAT
        and not BAD_NAME.search(r.get('公司名稱', ''))
        and phone8(r.get('電話', '')) not in seen_p
        and phone8(r.get('電話', '')) not in hist]
print('=' * 90)
print('补量池粗筛余量 %d | 来源 %s' % (
    len(cand), dict(Counter((r.get('數據源') or '').strip() for r in cand))))
print('类别 %s' % dict(Counter((r.get('類別') or '').strip() for r in cand)))
