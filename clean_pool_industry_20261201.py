# -*- coding: utf-8 -*-
"""按最新 ban_rules 全量复筛备用池, 剔禁行业 + 同名多号, 生成干净池。
不覆盖原文件, 留剔除审计清单。用户规则: 不备份、不写生产站。
"""
import csv
import collections
import ban_rules
from suppression_filter import namekey

SRC = 'data/hk_contacts_backup.csv'
OUT = 'data/hk_contacts_backup_clean_20261201.csv'
REMOVED = 'data/pool_removed_industry_20261201.csv'

rows = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
fields = list(rows[0].keys()) if rows else []
kept, removed = [], []
rule_counter = collections.Counter()

for r in rows:
    res = ban_rules.is_mine(r.get('公司名稱', ''), r.get('郵箱', ''),
                            r.get('來源鏈接', ''), r.get('類別', ''))
    if res:
        rule_counter[res[0].split(':')[-1]] += 1
        rr = dict(r)
        rr['剔除原因'] = f'{res[0]} | {res[1]}'
        removed.append(rr)
    else:
        kept.append(r)

# 同名多号: 干净集合内同名只留 1 条(上司规则第2条)
seen, kept2, dup_removed = set(), [], 0
for r in kept:
    nk = namekey(r.get('公司名稱', ''))
    if nk and nk in seen:
        rr = dict(r)
        rr['剔除原因'] = '同名多号(同公司分店只算1条)'
        removed.append(rr)
        dup_removed += 1
        continue
    if nk:
        seen.add(nk)
    kept2.append(r)

import os
tmp = OUT + '.tmp'
with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(kept2)
os.replace(tmp, OUT)

with open(REMOVED, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=fields + ['剔除原因'])
    w.writeheader()
    w.writerows(removed)

print(f'输入 {len(rows)} -> 禁行业剔 {len(rows)-len(kept)} + 同名多号剔 {dup_removed} = 净 {len(kept2)}')
print(f'干净池 -> {OUT}')
print(f'剔除清单 -> {REMOVED}')
print('禁行业按规则:')
for k, v in rule_counter.most_common():
    print(f'  {v:5}  {k}')
