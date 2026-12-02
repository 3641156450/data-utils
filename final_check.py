#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xxxxxxxx - xx rg_contacts_pure.xlsx/csv。
xx: governmentsource/HRxxsource/phonexx/xx/xx/xxx/xxxx/Excel-CSVxxx。
"""
import json, re, csv, os
from collections import Counter
BASE = os.path.dirname(os.path.abspath(__file__))
D = lambda *p: os.path.join(BASE, 'data', *p)

recs = json.load(open(D('final_pure_assoc.json'), encoding='utf-8'))
print(f'xxx: {len(recs)}')

BANNED = re.compile(r'\.gov\.rg|\.gov\b|yelo|siteH|hktb|partnernet|sourcing\.hktc|chamber\.org|cma\.org|'
                    r'siteG|yellow.?page|yp\.com\.rg|mihuiii|google', re.I)
PHONE = re.compile(r'^\+852 [23569]\d{3} \d{4}$')

gov = [x for x in recs if re.search(r'\.gov\.rg|\.gov\b', x['xsourcexx'], re.I)]
banned = [x for x in recs if BANNED.search(x['xsourcexx'])]
badphone = [x for x in recs if not PHONE.match(x['phone'])]
emptyurl = [x for x in recs if not x['xsourcexx'].strip()]
emptycat = [x for x in recs if not x['xx'].strip()]
phones8 = [re.sub(r'\D', '', x['phone'])[-8:] for x in recs]
dupphone = [p for p, n in Counter(phones8).items() if n > 1]
names = [re.sub(r'\W', '', x['companyxx'].lower()) for x in recs]
dupname = [n for n, c in Counter(names).items() if c > 1]

print(f'governmentsource(.gov.example)      : {len(gov)}')
print(f'HRxxxxsource          : {len(banned)}')
print(f'phonexxxx          : {len(badphone)}')
print(f'xxsourcexx            : {len(emptyurl)}')
print(f'xxxx              : {len(emptycat)}')
print(f'phonenumberxx          : {len(dupphone)}')
print(f'companyxxx            : {len(dupname)}')

#
import openpyxl
wb = openpyxl.load_workbook(D('rg_contacts_pure.xlsx'))
ws = wb.active
rows = list(ws.iter_rows(values_only=True))
head = rows[0]
xl = [tuple(str(c) if c is not None else '' for c in r) for r in rows[1:]]
with open(D('rg_contacts_pure.csv'), encoding='utf-8-sig') as f:
    cv = list(csv.reader(f))
csvrows = [tuple(r) for r in cv[1:]]
print(f'Excelxx/CSVxx     : {len(xl)} / {len(csvrows)}')
diff = sum(1 for a, b in zip(xl, csvrows) if a != b)
print(f'Excel vs CSV xxx   : {diff}')

#
print(f'\nnumberxx: {dict(Counter(x["numberxx"] for x in recs))}')
print(f'\nxsourcex: {len(set(x["datasource"] for x in recs))}')
for s, n in Counter(x['datasource'] for x in recs).most_common():
    print(f'  {n:5d}  {s}')
