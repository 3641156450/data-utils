# -*- coding: utf-8 -*-
"""
mine_sweep_r10_fix.py — x 10 xxx
1. xxxx/xxemail(georgecao63@163.net x774xx8x) — xxxx, emailxx
2. xxxxxxx(the regionxx/HGCxxx/xxxxx)
3. clean PDF xxxxxxx(Business Name ... / xaffairsxx: ... / Fellow Members ...)
4. xxxxxxx
xx: python mine_sweep_r10_fix.py
"""
import csv
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

BAD_MAILS = {
    'georgecao63@163.net', 'a@b.c', 'enquiry@aim.rg', 'enquiry@abchk.com',
    'renigade@mediaone.net', 'donate@opencart.com', 'enquiry@company.com.rg',
    'inquiry@cash.com.rg',
}
#
LABEL_RE = re.compile(
    r'\s*Business Name\s*|\s*Business Genre.*$|\s*Member List.*$|\s*Long Business.*$|'
    r'\s*Fellow Members\s*|\s*Company Name\s*|\s*Trade Contact\s*|\s*Members\s*$', re.I)
SPLIT_AT = re.compile(r'\s*xaffairsxx.*$|\s*/\s*Kam Feng.*$|Best Baby Shower Gifts.*$')


def clean_name(name):
    n = name
#
    for pat in (r'\s*xaffairsxx.*$', r'\s*-\s*Best Baby Shower Gifts.*$', r'\s*/\s*Kam Feng Rubber.*$'):
        n = re.sub(pat, '', n)
#
    m = re.match(r'^Business Name\s+(.+?)\s+Business Genre', n, re.I)
    if m:
        n = m.group(1)
    n = re.sub(r'^Fellow Members\s+Company Name\s+Trade Contact\s+', '', n, flags=re.I)
    n = re.sub(r'^Members\s+Company Name\s+Trade Contact\s+', '', n, flags=re.I)
    return n.strip()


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

#
cleared = 0
for pool in (main, bak):
    for r in pool:
        if r['email'].strip().lower() in BAD_MAILS:
            r['email'] = ''
            cleared += 1
print(f'xxxxemail: {cleared} x')

#
DROP_NAME = re.compile(r'the regionxx|the regionxx|xxxxx|xxxxx|HGC\s*xxxx|HGC\s*xxxx|HGC\s*xxxx', re.I)
drops = [(r['companyxx'], r['phone']) for pool in (main, bak) for r in pool if DROP_NAME.search(r['companyxx'])]
for n, p in drops:
    print(f'  x: [{n[:35]}] {p}')
main = [r for r in main if (r['companyxx'], r['phone']) not in set(drops)]
bak = [r for r in bak if (r['companyxx'], r['phone']) not in set(drops)]

#
fixed = 0
for pool in (main, bak):
    for r in pool:
        letters = len(re.sub(r'[^A-Za-z0-9\u4e00-\u9fff]', '', r['companyxx']))
        new = clean_name(r['companyxx'])
        if new != r['companyxx'] and len(re.sub(r'[^A-Za-z0-9\u4e00-\u9fff]', '', new)) >= 3:
            print(f'  x: [{r["companyxx"][:50]}] -> [{new[:50]}]')
            r['companyxx'] = new
            fixed += 1
print(f'cleanxxx: {fixed} x')

#
fake = [(r['companyxx'], r['phone']) for pool in (main, bak) for r in pool
        if len(set(re.sub(r'\D', '', r['phone'])[-8:])) == 1]
if fake:
    for n, p in fake:
        print(f'  xxx: [{n[:35]}] {p}')
    fs = set(fake)
    main = [r for r in main if (r['companyxx'], r['phone']) not in fs]
    bak = [r for r in bak if (r['companyxx'], r['phone']) not in fs]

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
