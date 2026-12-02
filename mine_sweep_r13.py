# -*- coding: utf-8 -*-
"""R13: QA xxxxxxxxx(R12 xxxxxxx)"""
import csv, re, os
from openpyxl import Workbook

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

#
DELETE_PATTERNS = [
#
    r'Region Jockey Club', r"Officers' Club CSD", r'The Standard Club', r'Emperor Club',
    # religion
    r'xxx', r'church|church',
#
    r'Rotary Club', r'Lions Club', r'Fringe Club', r'xxx|xxx', r'Club France',
    r'Ceo Club International', r'Lighthouse Club',
#
    r'Sky Muay Thai', r'Pony Club', r'G\.O\.A\.T\. Boxing', r'M15 Roller Skating',
    r'Alpha & Beta Sports', r'Fit Club', r'Golfers', r'Epic Mma', r'xxxx',
    r"Wan Chai Hornets", r'York Cambridge English', r'Royal Learning', r'Q Kids Club',
    r'Astrology Club', r'Joy Art Club',
#
    r'Mx5 Club', r'Type R Club', r'Land Rover Club', r'Contax Club', r'Hk Hobie Club', r'Fc Club',
#
    r'Ibeauty Club', r'nail club', r'FOOT JOY CLUB',
#
    r'Wealthwise Club', r'xxxxxx',
#
    r'xxxaffairs', r'Mediation Hunter', r'Joint Mediation Helpline',
#
    r'City Parking',
#
    r'xx\)', r'Place Branch',
]
DEL = re.compile('|'.join(r'(?:%s)' % p for p in DELETE_PATTERNS), re.I)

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
    m = DEL.search(r['companyxx'])
    if m:
        dropped.append(('x', r['companyxx'][:45], m.group(0)))
    else:
        m_keep.append(r)
for r in bak:
    m = DEL.search(r['companyxx'])
    if m:
        dropped.append(('x', r['companyxx'][:45], m.group(0)))
    else:
        b_keep.append(r)

print(f'xx {len(dropped)} x:')
for t, nm, w in dropped:
    print(f'  [{t}] {nm} | xx:{w}')

need = 10000 - len(m_keep)
if need > 0:
    bs = sorted(b_keep, key=lambda r: (0 if r['email'].strip() else 1, 0 if r['numberxx'] == 'xx' else 1))
    m_keep += bs[:need]
    b_keep = bs[need:]
    print(f'xxxxx {need} x')
print(f'xx: xx {len(m_keep)} | xx {len(b_keep)}')

write(m_keep, os.path.join(BASE, 'data', 'rg_contacts_main10000.xlsx'), os.path.join(BASE, 'data', 'rg_contacts_main10000.csv'))
write(b_keep, os.path.join(BASE, 'data', 'rg_contacts_backup.xlsx'), os.path.join(BASE, 'data', 'rg_contacts_backup.csv'))
print('xxx 4 xxx')
