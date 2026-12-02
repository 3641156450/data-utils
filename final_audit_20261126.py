# -*- coding: utf-8 -*-
"""桌面成品终检: ban_rules 全量扫雷 + 电话/邮箱唯一 + 格式 + 行业对账。

运行: python final_audit_20261126.py [xlsx路径]
退出码: 0=全绿  1=有雷
"""
import re
import sys
import json

import openpyxl

BASE = r'<HK_TOOLKIT_DIR>'
sys.path.insert(0, BASE)

import ban_rules  # noqa: E402
from reclean_deliver_20261126 import row_mine, bad_quality  # noqa: E402

WB = sys.argv[1] if len(sys.argv) > 1 else r'<DESKTOP_DIR>\hk_contacts_deliver_60000.xlsx'
FIELDS = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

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
print(f'[载入] {WB} -> {len(rows)} 行')

fail = []

# 1. ban_rules 全量扫雷
mines = []
for idx, r in enumerate(rows):
    m = row_mine(r)
    if m:
        mines.append((idx, m[0], m[1], r))
print(f'[扫雷] ban_rules 命中 {len(mines)}')
for idx, rule, hit, r in mines[:20]:
    print(f'   [{idx}] {rule} -> {hit!r} | {r["公司名稱"][:36]}')
if mines:
    fail.append('ban_rules 扫雷命中')

# 2. bad_quality 垃圾行
junk = [r for r in rows if bad_quality(r)]
print(f'[垃圾行] {len(junk)}')
if junk:
    fail.append('垃圾行')

# 3. 电话唯一性
phone_n = {}
for r in rows:
    p = re.sub(r'\D', '', r['電話'])[-8:]
    phone_n.setdefault(p, 0)
    phone_n[p] += 1
dup_p = {p: c for p, c in phone_n.items() if c > 1}
print(f'[电话] {len(rows)} 行 -> 唯一尾8位 {len(phone_n)} 个, 重复 {len(dup_p)}')
if dup_p:
    fail.append(f'电话重复 {len(dup_p)}')

# 4. 邮箱: 行内重复 + 行间重复 + 格式
EMAIL_RE = re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
emails, bad_fmt, dup_row, no_em = [], [], 0, 0
for r in rows:
    ems = [e.strip().lower() for e in r['郵箱'].replace(';', ',').replace('；', ',').split(',') if e.strip()]
    if len(ems) != len(set(ems)):
        dup_row += 1
    if not ems:
        no_em += 1
    for e in ems:
        if not EMAIL_RE.match(e):
            bad_fmt.append((r['公司名稱'], e))
        else:
            emails.append(e)
d_em = {}
for e in emails:
    d_em[e] = d_em.get(e, 0) + 1
dup_em = {e: c for e, c in d_em.items() if c > 1}
print(f'[邮箱] 带邮箱行 {len(rows)-no_em}, 无邮箱行 {no_em}; 唯一邮箱 {len(d_em)}, '
      f'行间重复 {len(dup_em)}, 行内重复 {dup_row}, 格式异常 {len(bad_fmt)}')
for n, e in bad_fmt[:5]:
    print(f'   格式异常: {n[:30]} -> {e!r}')
if dup_em or bad_fmt or dup_row:
    fail.append('邮箱问题')

# 5. 行业对账
cat = {}
for r in rows:
    cat[r['類別']] = cat.get(r['類別'], 0) + 1
print('[行业分布]', json.dumps(dict(sorted(cat.items(), key=lambda x: -x[1])), ensure_ascii=False))

# 6. 必填字段
missing = sum(1 for r in rows if not r['公司名稱'] or not r['電話'])
print(f'[必填] 缺公司名或电话 {missing}')
if missing:
    fail.append('必填缺失')

print()
if fail:
    print('!! 未全绿:', '; '.join(fail))
    sys.exit(1)
print('=== 终检全绿 ===')
