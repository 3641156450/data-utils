# -*- coding: utf-8 -*-
"""xxxxxxxxx(2026-12-01): xxx -> xxxx -> xx
xx: python -X utf8 pool_remove_delivered_20261201.py
"""
import csv
import os
import re
import shutil
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
POOL = os.path.join(DATA, 'rg_contacts_backup.csv')
DELIVER = os.path.join(DATA, 'rg_contacts_deliver_60000.csv')
TMP = POOL + '.tmp_20261201'
REMOVED_LOG = os.path.join(DATA, 'pool_removed_delivered_20261201.csv')
FIELDS = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']


def phone8(s):
    d = re.sub(r'\D', '', str(s or ''))
    return d[-8:] if len(d) >= 8 else ''


def main():
    with open(DELIVER, encoding='utf-8-sig') as f:
        delivered = {phone8(r['phone']) for r in csv.DictReader(f) if phone8(r['phone'])}
    with open(POOL, encoding='utf-8-sig') as f:
        rd = csv.DictReader(f)
        pool_fields = rd.fieldnames
        rows = list(rd)

    removed = [r for r in rows if phone8(r['phone']) in delivered]
    keep = [r for r in rows if phone8(r['phone']) not in delivered]
    print(f'xxxx {len(rows)} x | xxphone {len(delivered)} x')
    print(f'xx(xxxxxxxx): {len(removed)} x | xx: {len(keep)} x')

    if not removed:
        print('xxxx, xxxx')
        return 0

#
    with open(TMP, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=pool_fields)
        w.writeheader()
        w.writerows(keep)
    os.replace(TMP, POOL)

#
    with open(REMOVED_LOG, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=pool_fields)
        w.writeheader()
        w.writerows(removed)

#
    with open(POOL, encoding='utf-8-sig') as f:
        left = {phone8(r['phone']) for r in csv.DictReader(f)}
    clash = len(delivered & left)
    print(f'xx: xxxx {len(keep)} x | xxxxx {clash} x')
    print(f'xxxx -> {REMOVED_LOG}')
    return 0 if clash == 0 else 2


if __name__ == '__main__':
    sys.exit(main())
