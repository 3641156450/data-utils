# -*- coding: utf-8 -*-
"""剔桌面成品中 bad_quality 垃圾行, 从池回填补足 60000, 终检后原子写回桌面。

运行: python repair_junk_20261126.py
退出码: 0=成功  1=失败(不写桌面)
"""
import csv
import os
import re
import sys
import tempfile

import openpyxl

BASE = r'<HK_TOOLKIT_DIR>'
sys.path.insert(0, BASE)

import ban_rules  # noqa: E402
from daily_grow_backup import namekey, phone8  # noqa: E402
from reclean_deliver_20261126 import row_mine, bad_quality  # noqa: E402

DESK = r'<DESKTOP_DIR>\hk_contacts_deliver_60000.xlsx'
POOL = os.path.join(BASE, 'data', 'hk_contacts_backup.csv')
TARGET = 60000
FIELDS = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']


def load_xlsx(path):
    wb = openpyxl.load_workbook(path, read_only=True)
    ws = wb[wb.sheetnames[0]]
    rows = []
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i == 0:
            continue
        rows.append({FIELDS[j]: ('' if v is None else str(v).strip())
                     for j, v in enumerate(row[:len(FIELDS)])})
    wb.close()
    return rows


def ems_of(row):
    return [e.strip().lower() for e in row['郵箱'].replace(';', ',').replace('；', ',').split(',') if e.strip()]


def main():
    rows = load_xlsx(DESK)
    print(f'[载入] {len(rows)} 行')

    keep, removed, used_p, used_e = [], [], set(), set()
    for r in rows:
        if bad_quality(r) or row_mine(r):
            removed.append(r)
            continue
        keep.append(r)
        used_p.add(phone8(r['電話']))
        for e in ems_of(r):
            used_e.add(e)
    print(f'[剔雷] 剔 {len(removed)} (垃圾/扫雷), 余 {len(keep)}')

    need = TARGET - len(keep)
    print(f'[回填] 需补 {need}')

    added = 0
    if need > 0:
        with open(POOL, encoding='utf-8-sig') as f:
            pool = list(csv.DictReader(f))
        print(f'[池] {len(pool)} 行')
        for r in pool:
            if added >= need:
                break
            p = phone8(r.get('電話', ''))
            if len(p) != 8 or p in used_p:
                continue
            if bad_quality(r) or row_mine(r):
                continue
            es = [e.strip().lower() for e in (r.get('郵箱') or '').replace(';', ',').split(',') if e.strip()]
            if any(e in used_e for e in es):
                continue
            keep.append(r)
            used_p.add(p)
            used_e.update(es)
            added += 1
        print(f'[回填] 实补 {added}')
        if len(keep) != TARGET:
            print(f'!! 池子不足, 仅 {len(keep)} 行, 不写桌面')
            sys.exit(1)

    # 终检
    all_p = [phone8(r['電話']) for r in keep]
    if len(set(all_p)) != TARGET:
        print('!! 电话有重复, 不写桌面'); sys.exit(1)
    em_list = []
    for r in keep:
        es = ems_of(r)
        if len(es) != len(set(es)):
            print('!! 行内邮箱重复, 不写桌面'); sys.exit(1)
        em_list.extend(es)
    if len(set(em_list)) != len(em_list):
        print('!! 邮箱行间重复, 不写桌面'); sys.exit(1)
    EMAIL_RE = re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
    bad_e = [e for e in em_list if not EMAIL_RE.match(e)]
    if bad_e:
        print(f'!! 邮箱格式异常 {len(bad_e)}, 不写桌面'); sys.exit(1)
    mine = [r for r in keep if row_mine(r)]
    if mine:
        print(f'!! 扫雷残留 {len(mine)}, 不写桌面'); sys.exit(1)
    if len(keep) != TARGET:
        print(f'!! 行数 {len(keep)} != {TARGET}, 不写桌面'); sys.exit(1)
    print('[终检] 电话全唯一 / 邮箱全唯一合法 / 扫雷 0 / 行数 60000 — 通过')

    # 原子写桌面
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(FIELDS)
    for r in keep:
        ws.append([r.get(f, '') for f in FIELDS])
    fd, tmp = tempfile.mkstemp(suffix='.xlsx', dir=os.path.dirname(DESK))
    os.close(fd)
    wb.save(tmp)
    wb.close()
    os.replace(tmp, DESK)
    print(f'[写盘] {DESK} 完成, 共 {len(keep)} 行')

    # 记剔行日志
    if removed:
        log = os.path.join(BASE, 'data', f'repair_junk_removed_20261126.csv')
        with open(log, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS + ['原因'])
            w.writeheader()
            for r in removed:
                row = dict(r)
                row['原因'] = bad_quality(r) or str(row_mine(r))
                w.writerow(row)
        print(f'[日志] 剔行 -> {log} ({len(removed)} 条)')


if __name__ == '__main__':
    main()
