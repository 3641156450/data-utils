# -*- coding: utf-8 -*-
"""
mine_sweep_r18.py — xxx SiteA xxxxxxxx(2026-11-20)

xx: xxxxx(xxxxxx)xxxxxxx, xxxxxxxx。
xxx ban_rules.BANNED_URL_CATS(9 xxxx)xxxx, xxxx。
xxxxxxxx: xxxxxx > KEEP xx(xxxxxxxxxxx)。

xx:
    python mine_sweep_r18.py            # xxxxx, xxxxx csv+xlsx
    python mine_sweep_r18.py --dry-run  # xxxxxx
"""
import argparse
import csv
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

sys.path.insert(0, BASE)
import ban_rules  # noqa: E402


def write(rows, xp, cp):
    tmp = cp + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=HEAD)
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in HEAD})
    os.replace(tmp, cp)
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(HEAD)
    for r in rows:
        ws.append([r[k] for k in HEAD])
    wb.save(xp + '.tmp')
    os.replace(xp + '.tmp', xp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    path = os.path.join(DATA, 'rg_contacts_backup.csv')
    with open(path, encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    keep, dropped = [], []
    for r in rows:
        why = ban_rules._banned_cat(r.get('xsourcexx') or '')
        if why:
            dropped.append((r['companyxx'][:44], r['phone'], why[1]))
        else:
            keep.append(r)
    print(f'xx {len(rows)} x | xxxxx {len(dropped)} x | xx {len(keep)} x')
    for nm, ph, cat in dropped:
        print(f'  x: {nm} | {ph} | xx: {cat}')
    if dropped and not args.dry_run:
        write(keep, os.path.join(DATA, 'rg_contacts_backup.xlsx'), path)
        print(f'xxxxxx csv+xlsx: {len(rows)} -> {len(keep)}')
    elif args.dry_run:
        print('[xx] dry-run, xxxx')


if __name__ == '__main__':
    main()
