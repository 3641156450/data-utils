# -*- coding: utf-8 -*-
"""列出桌面成品中 bad_quality 命中的行, 按原因分组。"""
import re
import sys
from collections import Counter

import openpyxl

BASE = r'<HK_TOOLKIT_DIR>'
sys.path.insert(0, BASE)
from reclean_deliver_20261126 import bad_quality  # noqa: E402

FIELDS = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']
wb = openpyxl.load_workbook(r'<DESKTOP_DIR>\hk_contacts_deliver_60000.xlsx', read_only=True)
ws = wb[wb.sheetnames[0]]
rows = []
for i, row in enumerate(ws.iter_rows(values_only=True)):
    if i == 0:
        continue
    rows.append({FIELDS[j]: ('' if v is None else str(v).strip())
                 for j, v in enumerate(row[:len(FIELDS)])})
wb.close()

junk = [(i, r, bad_quality(r)) for i, r in enumerate(rows) if bad_quality(r)]
print('总数:', len(junk), '原因分布:', Counter(c for _, _, c in junk))
for i, r, c in junk[:25]:
    print(f'  [{i}] {c} | 名={r["公司名稱"][:34]!r} | 電話={r["電話"]!r} | 郵箱={r["郵箱"][:28]!r}')
