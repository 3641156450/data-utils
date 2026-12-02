# -*- coding: utf-8 -*-
"""R11 fix: xxxx/xx + emailxxxx + xxxx"""
import csv, re, os
from openpyxl import Workbook

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']
MAIL_RE = re.compile(r'^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$')

DELETE_KEYS = {
    ('Dr. Titania Tong', '+852 2810 1801'),      # dentistclinic URL=dental-care medicalx
    ('sallyyau123', '+852 2789 0358'),           # xxxxxx
    ('Vicupid Nail KWUN TONG xxxx', None),    # xx=xx
    ('jeunesse shops', None),                     # Jeunesse xxxxx
}
#
DIRTY_PREFIX = re.compile(r'^(xxxx|K L M N O P Q|supplier xxxx)')
REPAIR = {'K L M N O P Q R S T U V W X Y Z Apex Design & Engineering Co Ltd': 'Apex Design & Engineering Co Ltd'}


def nk(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())


def fix_mail(m):
    m = m.strip()
    if not m:
        return ''
    if ';' in m:
        m = m.split(';')[0].strip()
    if MAIL_RE.match(m):
        return m
#
    mm = re.match(r'^([A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,})[-._]', m)
    if mm and MAIL_RE.match(mm.group(1)):
        return mm.group(1)
    return ''  # xx/xxemailxx


def is_delete(r):
    n = r['companyxx'].strip()
    for name, phone in DELETE_KEYS:
        if n == name and (phone is None or r['phone'] == phone):
            return True
    if DIRTY_PREFIX.match(n) and nk(n) not in {nk(v) for v in REPAIR.values()}:
        return True
    return False


def process(rows):
    keep, dropped, repaired = [], 0, 0
    for r in rows:
        n = r['companyxx'].strip()
        if n in REPAIR:
            r['companyxx'] = REPAIR[n]
            repaired += 1
        new_mail = fix_mail(r['email'])
        if new_mail != r['email'].strip():
            r['email'] = new_mail
            repaired += 1
        if is_delete(r):
            dropped += 1
        else:
            keep.append(r)
    return keep, dropped, repaired


def write(rows, xp, cp):
    with open(cp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=HEAD)
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in HEAD})
    wb = Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(HEAD)
    for r in rows:
        ws.append([r[k] for k in HEAD])
    wb.save(xp)


main = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_main10000.csv'), encoding='utf-8-sig')))
bak = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_backup.csv'), encoding='utf-8-sig')))

main, d1, r1 = process(main)
bak, d2, r2 = process(bak)
print(f'xx: x {d1}, x {r1} | xx: x {d2}, x {r2}')

#
need = 10000 - len(main)
if need > 0:
    bs = sorted(bak, key=lambda r: (0 if r['email'].strip() else 1, 0 if r['numberxx'] == 'xx' else 1))
    main += bs[:need]
    bak = bs[need:]
print(f'xx {max(need, 0)} → xx {len(main)} | xx {len(bak)}')

#
seen = set()
m2 = []
for r in main:
    k = re.sub(r'\D', '', r['phone'])[-8:]
    if k in seen:
        continue
    seen.add(k)
    m2.append(r)
print(f'xxphonexxxx: {len(main)} → {len(m2)}')
main = m2

write(main, os.path.join(BASE, 'data', 'rg_contacts_main10000.xlsx'), os.path.join(BASE, 'data', 'rg_contacts_main10000.csv'))
write(bak, os.path.join(BASE, 'data', 'rg_contacts_backup.xlsx'), os.path.join(BASE, 'data', 'rg_contacts_backup.csv'))
print('xxx 4 xxx')

#
TUTOR = re.compile(r'^Tutor(?:Match|360|reng|Way)', re.I)
