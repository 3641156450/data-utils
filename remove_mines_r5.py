# -*- coding: utf-8 -*-
"""
remove_mines_r5.py — x 5 xxxxx
x mine_sweep_final.py xxxxxx xx+xxx xxxx,
xxxxxxxxxxxx(xemailxx、xxxx)xx 10,000 x, xx 4 xxx。
xxxxx: xx(xxxx) / court(xxx) / xx(xxxxxxxxx=xxxx)
xx: python remove_mines_r5.py
"""
import csv
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
D = lambda n: os.path.join(BASE, 'data', n)
MAIN_CSV, MAIN_XLSX = D('rg_contacts_main10000.csv'), D('rg_contacts_main10000.xlsx')
BAK_CSV, BAK_XLSX = D('rg_contacts_backup.csv'), D('rg_contacts_backup.xlsx')
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

# ---- x 5 xxxxx(xxxxxxxxx) ----
R5_MED = re.compile(
    r'xx|xxx|xxx|xxxx|xx|xx|xx|xx|xx|xx|xmed|xx|xx|xxxx|xxxx|physiotherap|chiropract|'
    r'orthopa|xx|xx|xxxxx|xxxx|xxx|xxxx|xxx|medx|medsci|medxxx|medscixx|'
    r'medicalxx|optometrist|dermat|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|'
    r'xx|xx|doctor|doctor|medx|xx|clinic|clinic|xxxaffairs|xxxx|xx|xx|xx|xx|xx|xx|xx|xx|xx|'
    r'xx|xx|medx|medx|medx|xx', re.I)
R5_MED_KEEP = re.compile(r'xxx|xxx|xxxx|xxxx|xx|xx|xxxx|xx|xx|xxxx|xxxx|xxxx|xxltdcompany|xxltdcompany', re.I)
R5_FIN = re.compile(
    r'xx|xx|xx|xx|xx|xx|xx|xx|money.?exchange|forex|xx|xx|'
    r'xx|mortgage|xx|xx|lending|xx|xx|xxx|xxx', re.I)
R5_REL = re.compile(r'xx|xx|church|church|xx|xx|xx|xx|xx|x|x|xx|xxx|xxx|xxx', re.I)
R5_GOV = re.compile(r'councillor|councillor|office(?!.*ltdcompany)|office(?!.*ltdcompany)|governmentxx|governmentxx', re.I)
R5_GIANT = re.compile(r'^CMA\s|Underwriters Laboratories|Bureau Veritas|SGS Region|Intertek|TÜV|TUV\b|DNV\b|UL Solutions', re.I)
R5_EDU_MAIL = re.compile(r'@([A-Za-z0-9.\-]*\.)?edu(\.rg)?$', re.I)


def is_mine(r):
    name = r['companyxx']
    if R5_MED_KEEP.search(name):
        return None
    if R5_MED.search(name):
        return f'medical {R5_MED.search(name).group(0)}'
    if R5_FIN.search(name):
        return f'finance {R5_FIN.search(name).group(0)}'
    if R5_REL.search(name):
        return f'religion {R5_REL.search(name).group(0)}'
    if R5_GOV.search(name) and 'ltdcompany' not in name:
        return f'government/xx {R5_GOV.search(name).group(0)}'
    if R5_GIANT.search(name):
        return f'xxxx/xx {name[:20]}'
    if R5_EDU_MAIL.search(r['email']):
        return f'educationxxemail {r["email"]}'
    return None


def write_out(rows_, xlsx_path, csv_path):
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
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
    wb.save(xlsx_path)


main = list(csv.DictReader(open(MAIN_CSV, encoding='utf-8-sig')))
bak = list(csv.DictReader(open(BAK_CSV, encoding='utf-8-sig')))
print(f'xx {len(main)} | xx {len(bak)}')

main_keep, main_drop = [], []
for r in main:
    reason = is_mine(r)
    if reason:
        main_drop.append((r, reason))
    else:
        main_keep.append(r)
bak_keep, bak_drop = [], []
for r in bak:
    reason = is_mine(r)
    if reason:
        bak_drop.append((r, reason))
    else:
        bak_keep.append(r)

print(f'xxxx {len(main_drop)} x:')
for r, why in main_drop:
    print(f'  - {why} | {r["companyxx"][:40]} | {r["phone"]}')
print(f'xxxxx {len(bak_drop)} x:')
for r, why in bak_drop[:30]:
    print(f'  - {why} | {r["companyxx"][:40]} | {r["phone"]}')
if len(bak_drop) > 30:
    print(f'  ...(x {len(bak_drop)-30} x)')

#
need = 10000 - len(main_keep)
bak_sorted = sorted(bak_keep,
                    key=lambda r: (0 if r['email'].strip() else 1,
                                   0 if r['numberxx'] == 'xx' else 1))
promoted = bak_sorted[:need]
new_backup = bak_sorted[need:]
new_main = main_keep + promoted
print(f'xx {len(main_keep)} + x {len(promoted)} = {len(new_main)} | xxx {len(new_backup)}')

#
def nk(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())

seen_ph, seen_nk = set(), set()
final_main, final_bak = [], []
for r in new_main:
    d8 = re.sub(r'\D', '', r['phone'])[-8:]
    k = nk(r['companyxx'])
    if d8 in seen_ph or (k and k in seen_nk):
        final_bak.append(r)
        continue
    seen_ph.add(d8)
    if k:
        seen_nk.add(k)
    final_main.append(r)
for r in new_backup:
    d8 = re.sub(r'\D', '', r['phone'])[-8:]
    k = nk(r['companyxx'])
    if d8 in seen_ph or (k and k in seen_nk):
        continue
    seen_ph.add(d8)
    if k:
        seen_nk.add(k)
    final_bak.append(r)
print(f'xxx: xx {len(final_main)} | xx {len(final_bak)}')

#
if len(final_main) < 10000 and final_bak:
    extra = final_bak[:10000 - len(final_main)]
    final_main += extra
    final_bak = final_bak[len(extra):]
    print(f'xxxx: xx {len(final_main)} | xx {len(final_bak)}')

write_out(final_main, MAIN_XLSX, MAIN_CSV)
write_out(final_bak, BAK_XLSX, BAK_CSV)
print('xxx 4 xxx')
