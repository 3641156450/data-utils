# -*- coding: utf-8 -*-
"""R12: QA xxxx(associationxsource+xx/parking/xxx) + lawxxxx + xxxx"""
import csv, re, os
from openpyxl import Workbook

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

#
#
ASSOC_NAME = re.compile(
    r'association|association|chamber|chamber|xx|xx|xxx|xxx|xxx|xx|xx|xx|xx|xx|xx|'
    r'xx|xx|xx|xx|xx|xx|xxxx|\bassociation\b|\bunion\b|\bfederation\b', re.I)
# 3) parking
PARK = re.compile(r'parking|parking|\bcar\s*park\b|\bcarpark\b|Wilson Parking|xx|xx', re.I)
#
CHAIN = re.compile(
    r'xx|xx|xxx|7-?Eleven|xxx|xxx|xxx|Starbucks|xxx|xxx|xxx|'
    r'xx(?:xx|xx| MX)?|Circle ?K|OKxxx|xxx|xx|xxxx|xx360|Japan Home|'
    r'xxx|Living Plaza|xx|Wellcome|ParknShop|xxx|Watsons|xx|Mannings|xx|SaSa|'
    r'xx|City Chain|McDonald|\bKFC\b', re.I)
#
LAW = re.compile(
    r'\blaw\s*(?:firm|office|offices|co|company)\b|law offices|lawyer|lawyer|lawyerxaffairs|lawyerxxx|'
    r'solicitors?\b|barristers?\b|\bOrrick\b|China E-law|Law\.asia|China Law Magazine|'
    r'Construction Law|Out-law|Law In The Middle East|Korner Law|Redneck Law|Devils Advocate|'
    r'Michael Andrew Law|Emily Pui-yu Law', re.I)
#
SPORT = re.compile(r'Hkfc Rugby|\bRugby\b|\bFootball Club\b', re.I)


def is_delete(r):
    name = r['companyxx']
    if 'siteA' not in r['datasource'].lower():
        return 'associationxsource'
    if ASSOC_NAME.search(name):
        return f'associationxx[{ASSOC_NAME.search(name).group(0)}]'
    if PARK.search(name):
        return f'parking[{PARK.search(name).group(0)}]'
    if CHAIN.search(name):
        return f'xx[{CHAIN.search(name).group(0)}]'
    if LAW.search(name):
        return f'law[{LAW.search(name).group(0)}]'
    if SPORT.search(name):
        return 'xxx'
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

m_keep, b_keep, reasons = [], [], {}
for r in main:
    why = is_delete(r)
    if why:
        reasons.setdefault(why, []).append(r)
    else:
        m_keep.append(r)
for r in bak:
    if not is_delete(r):
        b_keep.append(r)

print(f'xxxx {len(main)-len(m_keep)} x, xx:')
for k, v in sorted(reasons.items()):
    print(f'  {k}: {len(v)}')
print(f'xxxx {len(bak)-len(b_keep)} x')

#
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
