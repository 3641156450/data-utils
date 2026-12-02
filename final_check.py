#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""最终交付全量核验 - 针对 hk_contacts_pure.xlsx/csv。
检查: 政府源/HR点名源/电话格式/号段/重复/空链接/类别空缺/Excel-CSV一致性。
"""
import json, re, csv, os
from collections import Counter
BASE = os.path.dirname(os.path.abspath(__file__))
D = lambda *p: os.path.join(BASE, 'data', *p)

recs = json.load(open(D('final_pure_assoc.json'), encoding='utf-8'))
print(f'总条数: {len(recs)}')

BANNED = re.compile(r'\.gov\.hk|\.gov\b|yelo|hktdc|hktb|partnernet|sourcing\.hktc|chamber\.org|cma\.org|'
                    r'openrice|yellow.?page|yp\.com\.hk|mihuiii|google', re.I)
PHONE = re.compile(r'^\+852 [23569]\d{3} \d{4}$')

gov = [x for x in recs if re.search(r'\.gov\.hk|\.gov\b', x['來源鏈接'], re.I)]
banned = [x for x in recs if BANNED.search(x['來源鏈接'])]
badphone = [x for x in recs if not PHONE.match(x['電話'])]
emptyurl = [x for x in recs if not x['來源鏈接'].strip()]
emptycat = [x for x in recs if not x['類別'].strip()]
phones8 = [re.sub(r'\D', '', x['電話'])[-8:] for x in recs]
dupphone = [p for p, n in Counter(phones8).items() if n > 1]
names = [re.sub(r'\W', '', x['公司名稱'].lower()) for x in recs]
dupname = [n for n, c in Counter(names).items() if c > 1]

print(f'政府源(.gov.hk)      : {len(gov)}')
print(f'HR点名排除源          : {len(banned)}')
print(f'电话格式异常          : {len(badphone)}')
print(f'空来源链接            : {len(emptyurl)}')
print(f'类别空缺              : {len(emptycat)}')
print(f'电话号码重复          : {len(dupphone)}')
print(f'公司名重复            : {len(dupname)}')

# Excel/CSV 一致性
import openpyxl
wb = openpyxl.load_workbook(D('hk_contacts_pure.xlsx'))
ws = wb.active
rows = list(ws.iter_rows(values_only=True))
head = rows[0]
xl = [tuple(str(c) if c is not None else '' for c in r) for r in rows[1:]]
with open(D('hk_contacts_pure.csv'), encoding='utf-8-sig') as f:
    cv = list(csv.reader(f))
csvrows = [tuple(r) for r in cv[1:]]
print(f'Excel行数/CSV行数     : {len(xl)} / {len(csvrows)}')
diff = sum(1 for a, b in zip(xl, csvrows) if a != b)
print(f'Excel vs CSV 差异行   : {diff}')

# 号码类型
print(f'\n号码类型: {dict(Counter(x["號碼類型"] for x in recs))}')
print(f'\n来源数: {len(set(x["數據源"] for x in recs))}')
for s, n in Counter(x['數據源'] for x in recs).most_common():
    print(f'  {n:5d}  {s}')
