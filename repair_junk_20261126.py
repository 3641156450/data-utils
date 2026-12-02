# -*- coding: utf-8 -*-
"""xxxxxx bad_quality xxx, xxxxxx 60000, xxxxxxxxx。

xx: python repair_junk_20261126.py
xxx: 0=xx  1=xx(xxxx)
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

DESK = r'<DESKTOP_DIR>\rg_contacts_deliver_60000.xlsx'
POOL = os.path.join(BASE, 'data', 'rg_contacts_backup.csv')
TARGET = 60000
FIELDS = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']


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
    return [e.strip().lower() for e in row['email'].replace(';', ',').replace('；', ',').split(',') if e.strip()]


def main():
    rows = load_xlsx(DESK)
    print(f'[xx] {len(rows)} x')

    keep, removed, used_p, used_e = [], [], set(), set()
    for r in rows:
        if bad_quality(r) or row_mine(r):
            removed.append(r)
            continue
        keep.append(r)
        used_p.add(phone8(r['phone']))
        for e in ems_of(r):
            used_e.add(e)
    print(f'[xx] x {len(removed)} (xx/xx), x {len(keep)}')

    need = TARGET - len(keep)
    print(f'[xx] xx {need}')

    added = 0
    if need > 0:
        with open(POOL, encoding='utf-8-sig') as f:
            pool = list(csv.DictReader(f))
        print(f'[x] {len(pool)} x')
        for r in pool:
            if added >= need:
                break
            p = phone8(r.get('phone', ''))
            if len(p) != 8 or p in used_p:
                continue
            if bad_quality(r) or row_mine(r):
                continue
            es = [e.strip().lower() for e in (r.get('email') or '').replace(';', ',').split(',') if e.strip()]
            if any(e in used_e for e in es):
                continue
            keep.append(r)
            used_p.add(p)
            used_e.update(es)
            added += 1
        print(f'[xx] xx {added}')
        if len(keep) != TARGET:
            print(f'!! xxxx, x {len(keep)} x, xxxx')
            sys.exit(1)

#
    all_p = [phone8(r['phone']) for r in keep]
    if len(set(all_p)) != TARGET:
        print('!! phonexxx, xxxx'); sys.exit(1)
    em_list = []
    for r in keep:
        es = ems_of(r)
        if len(es) != len(set(es)):
            print('!! xxemailxx, xxxx'); sys.exit(1)
        em_list.extend(es)
    if len(set(em_list)) != len(em_list):
        print('!! emailxxxx, xxxx'); sys.exit(1)
    EMAIL_RE = re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
    bad_e = [e for e in em_list if not EMAIL_RE.match(e)]
    if bad_e:
        print(f'!! emailxxxx {len(bad_e)}, xxxx'); sys.exit(1)
    mine = [r for r in keep if row_mine(r)]
    if mine:
        print(f'!! xxxx {len(mine)}, xxxx'); sys.exit(1)
    if len(keep) != TARGET:
        print(f'!! xx {len(keep)} != {TARGET}, xxxx'); sys.exit(1)
    print('[xx] phonexxx / emailxxxxx / xx 0 / xx 60000 — xx')

#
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
    print(f'[xx] {DESK} xx, x {len(keep)} x')

#
    if removed:
        log = os.path.join(BASE, 'data', f'repair_junk_removed_20261126.csv')
        with open(log, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=FIELDS + ['xx'])
            w.writeheader()
            for r in removed:
                row = dict(r)
                row['xx'] = bad_quality(r) or str(row_mine(r))
                w.writerow(row)
        print(f'[xx] xx -> {log} ({len(removed)} x)')


if __name__ == '__main__':
    main()
