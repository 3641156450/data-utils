# -*- coding: utf-8 -*-
"""
mine_sweep_r9_fix.py — x 9 xxx
x: xxxphonexxxx / financexxx / medx / xxxx / xxxxxx / xxxx / xemail
x: xx ®/【】/xxxx/xxxxxx(xxxxxxx)
xx: python mine_sweep_r9_fix.py
"""
import csv
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

DROP = re.compile(
    r'\d{4}\s?\d{4}|TEL[:：]|phone\d|xx|xxxx|xxxx|xxx|xx|xx|'
    r'xxx|xxx|Methycobal|BELOTERO|Viartril|Xtreme Lashes|iFinGate|'
    r'^MANUFACTURING\s+LTD$|^INTERNATIONAL\s+LTD$|^COMPANY\s+LIMITED$|'
    r'xxxxx|xx|xx|xx|xx|xx.*\d{8}', re.I)
#
MULTI_SPLIT = re.compile(r'\s*[|｜]\s*.*\s*[|｜]|www\.|\bSEO\b|\bWeb Design\b|furniture & home|Online|xxxx|xxx|xx]')
CLEAN_CHARS = re.compile(r'®|【([^】]*)】|\u200b|\u200c|\u200d|\ufeff|\u00ad|Member Name:.*$')
SPLIT_NAME = re.compile(r'\s*[|｜]\s*')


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


def process(r):
    """xx (action, reason): drop / fix / keep"""
    name = r['companyxx']
    mail = r['email'].strip().lower()
    if DROP.search(name):
        return 'drop', f'xx {DROP.search(name).group(0)[:12]}'
    if mail.endswith('milonic.com') or mail.endswith('.top'):
        return 'drop', f'xemail {mail}'
    if MULTI_SPLIT.search(name):
        return 'drop', f'xxxx[{name[:30]}]'
    if SPLIT_NAME.search(name):
        main_name = SPLIT_NAME.split(name)[0].strip()
        if len(re.sub(r'[^A-Za-z0-9\u4e00-\u9fff]', '', main_name)) >= 3:
            return 'fix', main_name
        return 'drop', f'xxxxxx[{name[:30]}]'
    new_name = CLEAN_CHARS.sub(lambda m: m.group(1) if m.group(1) else '', name).strip()
    if new_name != name and len(re.sub(r'[^A-Za-z0-9\u4e00-\u9fff]', '', new_name)) >= 3:
        return 'fix', new_name
    if new_name != name:
        return 'drop', f'xxxxx[{name[:30]}]'
    return 'keep', ''


main = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_main10000.csv'), encoding='utf-8-sig')))
bak = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_backup.csv'), encoding='utf-8-sig')))

drops, fixes = [], []
for label, pool in (('xx', main), ('xx', bak)):
    for r in pool:
        act, val = process(r)
        if act == 'drop':
            drops.append((label, r, val))
        elif act == 'fix':
            fixes.append((label, r, val))
print(f'xx {len(drops)} x / xx {len(fixes)} x')
for label, r, v in drops[:50]:
    print(f'  [x {label}] {v} | {r["phone"]}')
if len(drops) > 50:
    print(f'  ...x {len(drops) - 50} x')
for label, r, v in fixes[:30]:
    print(f'  [x {label}] [{r["companyxx"][:40]}] -> [{v[:40]}]')

ids = set((r['companyxx'], r['phone']) for _, r, _ in drops)
main = [r for r in main if (r['companyxx'], r['phone']) not in ids]
bak = [r for r in bak if (r['companyxx'], r['phone']) not in ids]
fixed_names = {}
for label, r, v in fixes:
    key = (r['companyxx'], r['phone'])
    pool = main if label == 'xx' else bak
    for rr in pool:
        if (rr['companyxx'], rr['phone']) == key:
            rr['companyxx'] = v

#
need = 10000 - len(main)
if need > 0:
    bs = sorted(bak, key=lambda r: (0 if r['email'].strip() else 1,
                                    0 if r['numberxx'] == 'xx' else 1))
    main += bs[:need]
    bak = bs[need:]
    print(f'xxxx {need} x')

#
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
