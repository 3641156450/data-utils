#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xxxx1xxx Excel/CSV(7x), xxxxxxxx。"""
import json, csv, os
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

BASE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(BASE + '/data/final_10000.json', encoding='utf-8'))
cols = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

# CSV
csv_path = os.path.join(BASE, 'data', 'rg_contacts_gov.csv')
with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
    w.writeheader()
    for x in d:
        w.writerow({k: x.get(k, '') for k in cols})

# Excel
wb = Workbook()
ws = wb.active
ws.title = 'the regionenterprisecontact'
ws.append(cols)
head_fill = PatternFill('solid', fgColor='1F4E78')
head_font = Font(color='FFFFFF', bold=True)
for c in range(1, len(cols) + 1):
    cell = ws.cell(row=1, column=c)
    cell.fill = head_fill
    cell.font = head_font
    cell.alignment = Alignment(horizontal='center', vertical='center')
for x in d:
    ws.append([x.get(k, '') for k in cols])

widths = [55, 18, 10, 20, 32, 60, 14]
for i, w in enumerate(widths, 1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = 'A2'
xlsx_path = os.path.join(BASE, 'data', 'rg_contacts_gov.xlsx')
wb.save(xlsx_path)

#
rows_csv = list(csv.reader(open(csv_path, encoding='utf-8-sig')))
diff = 0
for i, x in enumerate(d):
    for j, k in enumerate(cols):
        if str(x.get(k, '')) != rows_csv[i+1][j]:
            diff += 1
print('Excel rows:', len(d) + 1, '| CSV rows:', len(rows_csv))
print('Excel/CSV diff cells:', diff)
print('Saved:', xlsx_path)
print('Saved:', csv_path)
