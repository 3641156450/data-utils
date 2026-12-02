# -*- coding: utf-8 -*-
"""R14: URL slug xxxx(SiteA URL slug xx token xx)"""
import csv, re, os, sys
from openpyxl import Workbook

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

#
TOKEN_EXACT = {
    'beauty', 'salon', 'skin', 'spa', 'nail', 'lawyer', 'law', 'bank', 'banks',
    'insurance', 'mortgage', 'forex', 'pawn', 'tutor', 'tutors', 'tuition',
    'school', 'academy', 'kindergarten', 'church', 'temple', 'mission',
}
#
TOKEN_PREFIX = ('physio', 'chiro', 'medic', 'doctor', 'clinic', 'dental',
                'optom', 'optical', 'account', 'secretari', 'auditing', 'auditor')
#
EXPLICIT = re.compile(
    r'(?i)(omdayspa|ipopspa|skin79|mtm.?skincare|skinbasic|westlaw|lawlive|'
    r'Khoob.?Surat|Professional.?Beauty.?Devices|International.?Doctors|Teamedics|'
    r'Medicom|Creation.?Nail|Partynail|Solely.?Optical|Egg.?Optical|'
    r'Accounting.?Kingdom|S.?&.?G.?Accounting|Wise.?Accounting|Certified.?Public.?Account|'
    r'BeautyTalk|M.?beauty|Wally.?Beauty|Wilvic.?Beauty|sincere.?beauty|Bf.?beauty|'
    r'La.?La.?Beauty|G2.?Beauty|Uwa.?Beauty|Yesbeauty|Syma.?Beauty|Beautydj|Hair.?Beauty|'
    r'Kids.?Salon|salon.?i.?forward|Salon.?Beijing|C.?Nail|Private.?I.?Garden)')
#
KEEP = re.compile(r'(?i)(LAWSGROUP|Anteros.?Lawson|Space|Aerospace|Span.?Asia|'
                  r'Transmission|Emission|LA Sp?a|Lawson|Sim|'
                  r'Bruce.?Law|Adva.?Optical|Doctor.?Web)')
#


def is_mine(r):
    parts = [x for x in r['xsourcexx'].rstrip('/').split('/') if x]
    name = r['companyxx']
    if KEEP.search(name):
        return None
    if EXPLICIT.search(name) or (len(parts) >= 5 and EXPLICIT.search(parts[4])):
        return 'explicit'
    if len(parts) >= 5 and parts[2] == 'company':
        tokens = parts[4].split('-')
        for t in tokens:
            if t in TOKEN_EXACT:
                return f'token[{t}]'
            for p in TOKEN_PREFIX:
                if t.startswith(p):
                    return f'prefix[{t}]'
    return None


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

m_keep, b_keep, dropped = [], [], []
for r in main:
    why = is_mine(r)
    if why:
        dropped.append(('x', r['companyxx'][:40], why))
    else:
        m_keep.append(r)
for r in bak:
    why = is_mine(r)
    if why:
        dropped.append(('x', r['companyxx'][:40], why))
    else:
        b_keep.append(r)

print(f'xx {len(dropped)} x:')
for t, nm, w in dropped:
    print(f'  [{t}] {nm} | {w}')

need = 10000 - len(m_keep)
if need > 0:
    bs = sorted(b_keep, key=lambda r: (0 if r['email'].strip() else 1, 0 if r['numberxx'] == 'xx' else 1))
    m_keep += bs[:need]
    b_keep = bs[need:]
    print(f'xx {need}')
print(f'xx: xx {len(m_keep)} | xx {len(b_keep)}')
write(m_keep, os.path.join(BASE, 'data', 'rg_contacts_main10000.xlsx'), os.path.join(BASE, 'data', 'rg_contacts_main10000.csv'))
write(b_keep, os.path.join(BASE, 'data', 'rg_contacts_backup.xlsx'), os.path.join(BASE, 'data', 'rg_contacts_backup.csv'))
print('xxx 4 xxx')
