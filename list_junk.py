# -*- coding: utf-8 -*-
"""xxxxxxx bad_quality xxxx, xxxxx。"""
import re
import sys
from collections import Counter

import openpyxl

BASE = r'<HK_TOOLKIT_DIR>'
sys.path.insert(0, BASE)
from reclean_deliver_20261126 import bad_quality  # noqa: E402

FIELDS = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']
wb = openpyxl.load_workbook(r'<DESKTOP_DIR>\rg_contacts_deliver_60000.xlsx', read_only=True)
ws = wb[wb.sheetnames[0]]
rows = []
for i, row in enumerate(ws.iter_rows(values_only=True)):
    if i == 0:
        continue
    rows.append({FIELDS[j]: ('' if v is None else str(v).strip())
                 for j, v in enumerate(row[:len(FIELDS)])})
wb.close()

junk = [(i, r, bad_quality(r)) for i, r in enumerate(rows) if bad_quality(r)]
print('xx:', len(junk), 'xxxx:', Counter(c for _, _, c in junk))
for i, r, c in junk[:25]:
    print(f'  [{i}] {c} | x={r["companyxx"][:34]!r} | phone={r["phone"]!r} | email={r["email"][:28]!r}')
