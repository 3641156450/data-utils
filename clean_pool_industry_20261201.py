# -*- coding: utf-8 -*-
"""xxx ban_rules xxxfilterxxx, xxxx + xxxx, xxxxx。
xxxxxx, xxxxxxx。xxxx: xxx、xxxxx。
"""
import csv
import collections
import ban_rules
from suppression_filter import namekey

SRC = 'data/rg_contacts_backup.csv'
OUT = 'data/rg_contacts_backup_clean_20261201.csv'
REMOVED = 'data/pool_removed_industry_20261201.csv'

rows = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
fields = list(rows[0].keys()) if rows else []
kept, removed = [], []
rule_counter = collections.Counter()

for r in rows:
    res = ban_rules.is_mine(r.get('companyxx', ''), r.get('email', ''),
                            r.get('xsourcexx', ''), r.get('xx', ''))
    if res:
        rule_counter[res[0].split(':')[-1]] += 1
        rr = dict(r)
        rr['xxxx'] = f'{res[0]} | {res[1]}'
        removed.append(rr)
    else:
        kept.append(r)

#
seen, kept2, dup_removed = set(), [], 0
for r in kept:
    nk = namekey(r.get('companyxx', ''))
    if nk and nk in seen:
        rr = dict(r)
        rr['xxxx'] = 'xxxx(xcompanyxxxx1x)'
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
    w = csv.DictWriter(f, fieldnames=fields + ['xxxx'])
    w.writeheader()
    w.writerows(removed)

print(f'xx {len(rows)} -> xxxx {len(rows)-len(kept)} + xxxxx {dup_removed} = x {len(kept2)}')
print(f'xxx -> {OUT}')
print(f'xxxx -> {REMOVED}')
print('xxxxxx:')
for k, v in rule_counter.most_common():
    print(f'  {v:5}  {k}')
