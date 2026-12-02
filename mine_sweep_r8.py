# -*- coding: utf-8 -*-
"""
mine_sweep_r8.py — x 8 xxx: xcompanyxxx(xxxxxx)
xxx/xxxx/xxxxxx(Co., Ltd. / 89268 / 323 xxxxx)xxxxx, xxxx。
xx: python mine_sweep_r8.py
"""
import csv
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

JUNK_START = re.compile(
    r'^(Co|Ltd|Limited|Inc|Company|Comp|Holdings?|Intl|Int|and|the|of|for|rg|region|'
    r'company|group|enterpris|industrial|manufactur|trading|international|'
    r'phone|xx|tel|fax|email|xx|contact)\b[.,]?\s*(Ltd|Limited|Company|Co)?[.,]*$', re.I)


def dirty(name):
    n = name.strip()
    if not n:
        return 'xx'
#
    if re.fullmatch(r'[(\+]?\s*852[\s)\-]*[\d\s\-()]+', n):
        return f'phonenumberxx[{n}]'
    letters = re.sub(r'[^A-Za-z0-9\u4e00-\u9fff]', '', n)
#
    if re.fullmatch(r'[0-9]+', letters):
        return f'xxxx[{n}]'
#
    if JUNK_START.match(n):
        return f'xxx[{n}]'
    return None


def nk(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())


def write_out(rows_, xp, cp):
    with open(cp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=HEAD)
        w.writeheader()
        for r in rows_:
            w.writerow({k: r[k] for k in HEAD})
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(HEAD)
    for r in rows_:
        ws.append([r[k] for k in HEAD])
    wb.save(xp)


main = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_main10000.csv'), encoding='utf-8-sig')))
bak = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_backup.csv'), encoding='utf-8-sig')))

m = [(r, dirty(r['companyxx'])) for r in main]
m = [(r, w) for r, w in m if w]
b = [(r, dirty(r['companyxx'])) for r in bak]
b = [(r, w) for r, w in b if w]
print(f'xxxx: xx {len(m)} | xx {len(b)}')
for r, w in m + b:
    print(f'  - {w} | {r["phone"]} | {r["xsourcexx"][:60]}')

if m or b:
    ids = set((r['companyxx'], r['phone']) for r, _ in m + b)
    main = [r for r in main if (r['companyxx'], r['phone']) not in ids]
    bak = [r for r in bak if (r['companyxx'], r['phone']) not in ids]
    need = 10000 - len(main)
    if need > 0:
        bs = sorted(bak, key=lambda r: (0 if r['email'].strip() else 1,
                                        0 if r['numberxx'] == 'xx' else 1))
        main += bs[:need]
        bak = bs[need:]
        print(f'xxxx {need} x')
    seen_ph, seen_k = set(), set()
    fm, fb = [], []
    for rows_, tag in ((main, 'm'), (bak, 'b')):
        for r in rows_:
            d8 = re.sub(r'\D', '', r['phone'])[-8:]
            k = nk(r['companyxx'])
            if d8 in seen_ph or (k and k in seen_k):
                if tag == 'm':
                    fb.append(r)
                continue
            seen_ph.add(d8)
            if k:
                seen_k.add(k)
            (fm if tag == 'm' else fb).append(r)
    write_out(fm, os.path.join(BASE, 'data', 'rg_contacts_main10000.xlsx'),
              os.path.join(BASE, 'data', 'rg_contacts_main10000.csv'))
    write_out(fb, os.path.join(BASE, 'data', 'rg_contacts_backup.xlsx'),
              os.path.join(BASE, 'data', 'rg_contacts_backup.csv'))
    print(f'xxx: xx {len(fm)} | xx {len(fb)}')
