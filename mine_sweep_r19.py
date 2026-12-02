# -*- coding: utf-8 -*-
"""
mine_sweep_r19.py — xxxxxxfilter(ban_rules xxxxxxx) + xxxxxxxxxx

xx:
  ban_rules x 12 xxxxxxx AST xxxx, xxxxxxxxx(xxxxxx):
    A. xxxxx: r11 x MAIL_RE/PHONE_RE x「xxxxxxx」xxxxxxx,
       xxxxxxx, xxxxx「emailxxxx=x」→ VALIDITY_SKIP xx
    B. xxxx: PHONE_IN_NAME/NAME_WIDE/ASSOC_NAME/CHAIN/R7B/R7_EN/R5_MED/JS_DOMAIN
       sourcexxxxcompanyx(xxx), xxxxxxxxx → FIELD_SCOPE xx
       (the regionxxemailxxxphonexx wpk25171920@gmail.com xxemail, xxx)
    C. xxxxxx: GOV_WIDE x court(xxx)/ofca(URL base64 xx) → RULE_HIT_EXCLUDE
  xxx: xxxx CAT_BAN xx KEEP xx(x R18 URL xxxx),
  xx OSM source shop=optician→xx「medical」xxxxxx(xx)xxxxx。

xx(2026-11-20 xfilter 21,986 x):
  - x 28 x: xxsecretary 6(slug accounting) / forex finance 4 / medical 4 / spa-centre 1 /
    xxxx(®™·•) 6 / xx / xxx(x\b) / Laboratory xx 4 / OSM xxmedical 1 /
    HKUSU(xuniversityxx, association+educationxxx, xxxx)
  - xx 2 x(R5_MED xxxxxx): Glowbiotics RG / Derm-Mart
  - xxxxxxx(xxxxx)

xx:
  python mine_sweep_r19.py --dry-run   # xxx
  python mine_sweep_r19.py             # xxxxx csv+xlsx(xxxx)
"""
import csv
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
BACKUP_CSV = os.path.join(DATA, 'rg_contacts_backup.csv')
MAIN_CSV = os.path.join(DATA, 'rg_contacts_main10000.csv')
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

sys.path.insert(0, BASE)
import ban_rules  # noqa: E402

#
MANUAL_MINES = {
    'HKUSU': 'association+educationxxx(xuniversityxx)',
}


def key_of(row):
    return (row['companyxx'], row['phone'], row['xsourcexx'])


def sweep(path, delete):
    n_total = n_del = 0
    rows, dels = [], []
    with open(path, encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == HEAD, f'xxxxx: {reader.fieldnames}'
        for r in reader:
            n_total += 1
            m = ban_rules.is_mine(r['companyxx'], r['email'], r['xsourcexx'], r['xx'])
            manual = MANUAL_MINES.get(r['companyxx'])
            if m or manual:
                why = f'{m[0]}|{m[1]}' if m else f'xx|{manual}'
                dels.append((r['companyxx'][:40], r['phone'], r['xx'], why))
                if delete:
                    continue
            rows.append(r)
    if delete and len(rows) < n_total:
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=HEAD)
            w.writeheader()
            for r in rows:
                w.writerow({k: r[k] for k in HEAD})
        os.replace(tmp, path)
        from openpyxl import load_workbook, Workbook
        xlsx = path.replace('.csv', '.xlsx')
        wb = Workbook()
        ws = wb.active
        ws.title = 'contacts'
        ws.append(HEAD)
        for r in rows:
            ws.append([r[k] for k in HEAD])
        wb.save(xlsx + '.tmp')
        os.replace(xlsx + '.tmp', xlsx)
    return n_total, n_del if not delete else n_total - len(rows), dels


def main():
    delete = '--dry-run' not in sys.argv
    print(f'=== R19 xxxxxxfilter({"xx" if delete else "dry-run"}) ===')
    n, d, dels = sweep(BACKUP_CSV, delete)
    print(f'xxx: {n} x, xx {d} x')
    for name, phone, cat, why in dels:
        print(f'  x: {name} | {phone} | {cat} | {why}')
    nm, dm, delsm = sweep(MAIN_CSV, False)   # xxxxxxx
    print(f'xx(xxxxx): {nm} x, xx {dm} x')
    for name, phone, cat, why in delsm:
        print(f'  [xxxx] {name} | {phone} | {cat} | {why}')
    if delete:
        print(f'xx: xxx {n} -> {n - d}')


if __name__ == '__main__':
    main()
