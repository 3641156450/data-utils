# -*- coding: utf-8 -*-
"""
remove_mines_r6.py — x 6 xxxxx(xxxxx + xxxxxx)
remove_mines_r5.py xxxxxx:
  - pawn xx(finance)  - nursing xx/xx  - acupuncture xx  - xxxx/xx/checkup
  - DNA/Bio-rad/Core Lab xxxx    - governmentxxxx(xxxxx/xxxxx/xxxxx/xxxxx/xxxx/xxx)
  - enterprisexx/xxxaffairs(secretaryx)        - xx(religion)        - Englishtown(xxeducation)
  - xxemail(email.com / domain.com / yourname@)
x xx+xxx xxxx, xxxxxxxxxxx。
xx: python remove_mines_r6.py
"""
import csv
import re

BASE = __file__.rsplit('\\', 1)[0] if '\\' in __file__ else '.'
import os
BASE = os.path.dirname(os.path.abspath(__file__))
D = lambda n: os.path.join(BASE, 'data', n)
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

R6 = re.compile(
    r'\bpawn|xx|xx|nursing|xx|xx|xx|xx|xx|'
    r'acupuncture|xx|xx|xx.*?(xx|xx)|xx.*?(xx|xx)|xx|xx|checkup|checkup|'
    r'\bDNA\b|Bio-?rad|Core Lab|Englishtown|'
    r'xx|xx|xxxxx|xxxxx|xxxxx|xxxxx|xxxxx|xxxxx|'
    r'xx|xx|xxx|xxx|xx|xx|'
    r'enterprisexx|enterprisexx|xxxaffairs|xxxx', re.I)
PLACEHOLDER_MAIL = re.compile(r'@(email\.com|domain\.com)$', re.I)


def is_mine(r):
    name = r['companyxx']
#
    if re.search(r'Metals Testing|FT Laboratories|Kam.s Laboratories|xxxx|xxxx|'
                 r'Sdtl Biofactor|Design Laboratory|Emission Laboratory', name, re.I):
        return None
    if R6.search(name):
        return f'R6 {R6.search(name).group(0)}'
    if PLACEHOLDER_MAIL.search(r['email']):
        return f'xxemail {r["email"]}'
    return None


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


main = list(csv.DictReader(open(D('rg_contacts_main10000.csv'), encoding='utf-8-sig')))
bak = list(csv.DictReader(open(D('rg_contacts_backup.csv'), encoding='utf-8-sig')))

main_drop = [(r, is_mine(r)) for r in main]
main_mines = [(r, w) for r, w in main_drop if w]
bak_mines = [(r, is_mine(r)) for r in bak]
bak_mines = [(r, w) for r, w in bak_mines if w]

print(f'xx R6 xx: {len(main_mines)}')
for r, w in main_mines:
    print(f'  - {w} | {r["companyxx"][:40]} | {r["phone"]}')
print(f'xxx R6 xx: {len(bak_mines)}')
for r, w in bak_mines:
    print(f'  - {w} | {r["companyxx"][:40]} | {r["phone"]}')

main = [r for r in main if not is_mine(r)]
bak = [r for r in bak if not is_mine(r)]

#
need = 10000 - len(main)
if need > 0:
    bak_sorted = sorted(bak, key=lambda r: (0 if r['email'].strip() else 1,
                                            0 if r['numberxx'] == 'xx' else 1))
    main += bak_sorted[:need]
    bak = bak_sorted[need:]
    print(f'xxxx {need} x')

#
def nk(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())

seen_ph, seen_nk = set(), set()
final_main = []
for r in main:
    d8 = re.sub(r'\D', '', r['phone'])[-8:]
    k = nk(r['companyxx'])
    if d8 in seen_ph or (k and k in seen_nk):
        bak.append(r)
        continue
    seen_ph.add(d8)
    if k:
        seen_nk.add(k)
    final_main.append(r)
final_bak = []
for r in bak:
    d8 = re.sub(r'\D', '', r['phone'])[-8:]
    k = nk(r['companyxx'])
    if d8 in seen_ph or (k and k in seen_nk):
        continue
    seen_ph.add(d8)
    if k:
        seen_nk.add(k)
    final_bak.append(r)

print(f'xx: xx {len(final_main)} | xx {len(final_bak)}')
write_out(final_main, D('rg_contacts_main10000.xlsx'), D('rg_contacts_main10000.csv'))
write_out(final_bak, D('rg_contacts_backup.xlsx'), D('rg_contacts_backup.csv'))
print('xxx 4 xxx')
