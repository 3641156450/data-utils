# -*- coding: utf-8 -*-
"""xxxxxx: ban_rules xxxx + phone/emailxx + xx + xxxx。

xx: python final_audit_20261126.py [xlsxxx]
xxx: 0=xx  1=xx
"""
import re
import sys
import json

import openpyxl

BASE = r'<HK_TOOLKIT_DIR>'
sys.path.insert(0, BASE)

import ban_rules  # noqa: E402
from reclean_deliver_20261126 import row_mine, bad_quality  # noqa: E402

WB = sys.argv[1] if len(sys.argv) > 1 else r'<DESKTOP_DIR>\rg_contacts_deliver_60000.xlsx'
FIELDS = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

rows = []
wb = openpyxl.load_workbook(WB, read_only=True)
ws = wb[wb.sheetnames[0]]
header = None
for i, row in enumerate(ws.iter_rows(values_only=True)):
    if i == 0:
        header = list(row)
        continue
    rows.append({FIELDS[j]: ('' if v is None else str(v).strip())
                 for j, v in enumerate(row[:len(FIELDS)])})
wb.close()
print(f'[xx] {WB} -> {len(rows)} x')

fail = []

#
mines = []
for idx, r in enumerate(rows):
    m = row_mine(r)
    if m:
        mines.append((idx, m[0], m[1], r))
print(f'[xx] ban_rules xx {len(mines)}')
for idx, rule, hit, r in mines[:20]:
    print(f'   [{idx}] {rule} -> {hit!r} | {r["companyxx"][:36]}')
if mines:
    fail.append('ban_rules xxxx')

#
junk = [r for r in rows if bad_quality(r)]
print(f'[xxx] {len(junk)}')
if junk:
    fail.append('xxx')

#
phone_n = {}
for r in rows:
    p = re.sub(r'\D', '', r['phone'])[-8:]
    phone_n.setdefault(p, 0)
    phone_n[p] += 1
dup_p = {p: c for p, c in phone_n.items() if c > 1}
print(f'[phone] {len(rows)} x -> xxx8x {len(phone_n)} x, xx {len(dup_p)}')
if dup_p:
    fail.append(f'phonexx {len(dup_p)}')

#
EMAIL_RE = re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
emails, bad_fmt, dup_row, no_em = [], [], 0, 0
for r in rows:
    ems = [e.strip().lower() for e in r['email'].replace(';', ',').replace('；', ',').split(',') if e.strip()]
    if len(ems) != len(set(ems)):
        dup_row += 1
    if not ems:
        no_em += 1
    for e in ems:
        if not EMAIL_RE.match(e):
            bad_fmt.append((r['companyxx'], e))
        else:
            emails.append(e)
d_em = {}
for e in emails:
    d_em[e] = d_em.get(e, 0) + 1
dup_em = {e: c for e, c in d_em.items() if c > 1}
print(f'[email] xemailx {len(rows)-no_em}, xemailx {no_em}; xxemail {len(d_em)}, '
      f'xxxx {len(dup_em)}, xxxx {dup_row}, xxxx {len(bad_fmt)}')
for n, e in bad_fmt[:5]:
    print(f'   xxxx: {n[:30]} -> {e!r}')
if dup_em or bad_fmt or dup_row:
    fail.append('emailxx')

#
cat = {}
for r in rows:
    cat[r['xx']] = cat.get(r['xx'], 0) + 1
print('[xxxx]', json.dumps(dict(sorted(cat.items(), key=lambda x: -x[1])), ensure_ascii=False))

#
missing = sum(1 for r in rows if not r['companyxx'] or not r['phone'])
print(f'[xx] xcompanyxxphone {missing}')
if missing:
    fail.append('xxxx')

print()
if fail:
    print('!! xxx:', '; '.join(fail))
    sys.exit(1)
print('=== xxxx ===')
