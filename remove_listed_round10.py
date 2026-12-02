# -*- coding: utf-8 -*-
"""
x10xxx：xxxxxxxxpublicco / xxxx / xxfinancexx。
xxxxxx（xxxxxxxphonexx）：
  xxxx 1114.RG、xxxx 0057.RG、xxxx 0716.RG、xxxx 0152.RG、
  xxxxx 8270.RG、xxxx 8132.RG、xxx 0303.RG、xxxx 3883.RG、
  xxxx 8448.RG、L&A International 8195.RG、Zibao Metals(LSE:ZBO)、
  xxxx/xx 0062 x、xxxx(x Menlo Capital, SFC xx)、
  Noritz xx(xx 5943.T)xxxxxx。

xx：
  python remove_listed_round10.py            # dry-run，xxxxx
  python remove_listed_round10.py --apply     # xxxxxxx + xx CSV
xphone(xxx)xxxx，xxxxx/xxxxxxxxxx。
"""
import argparse, csv, io, os, re, shutil, sys
import openpyxl
sys.stdout.reconfigure(encoding='utf-8')

XLSX = 'data/contacts_data.xlsx'
CSV = 'data/contacts_data.csv'
BAK_X = 'data/contacts_data.before_round10c.xlsx'
BAK_C = 'data/contacts_data.before_round10c.csv'

#
TARGETS = [
    ('85227755300', 'Akzo Nobel'),              # xxxxxx，xx 2775 5300 xx
    ('85236558228', 'AEGON DIRECT MARKETING'),  # xxxxinsurancexx，finance
    ('85223763000', 'Maxim Integrated Prods'),  # xxxxx，xxxxxx
]

def dg(s):
    return re.sub(r'\D', '', str(s or ''))

def load():
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    rows = [list(r[:6]) for r in wb['contacts'].iter_rows(values_only=True)]
    wb.close()  # xxxxxx，xxxx os.replace xxxxxxx
    hdr = rows[0]
    body = [r for r in rows[1:] if any(c is not None and str(c).strip() != '' for c in r)]
    return hdr, body

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    hdr, body = load()
    print(f'xxxx {len(body)}')

#
    tel_index = {}
    for i, r in enumerate(body):
        tel_index.setdefault(dg(r[1]), []).append(i)

    remove_idx = set()
    ok = True
    for tel, kw in TARGETS:
        hits = tel_index.get(tel, [])
        if len(hits) != 1:
            print(f'  [ERR] phone {tel} xx {len(hits)} x（xx1）: {[body[h][0] for h in hits]}')
            ok = False
            continue
        idx = hits[0]
        name = str(body[idx][0])
        if kw.lower() not in name.lower():
            print(f'  [ERR] phone {tel} xx "{name}" xxxxx "{kw}"')
            ok = False
            continue
        print(f'  [OK] {name} | {body[idx][1]}')
        remove_idx.add(idx)

    if not ok:
        print('\nxxxxxxx，xx（xxxxxx）。')
        sys.exit(1)

    print(f'\nxxx {len(remove_idx)} x；xxx {len(body)-len(remove_idx)} x')

    if not args.apply:
        print('\n[dry-run] xxx。xxxxxx --apply。')
        return

#
    shutil.copy2(XLSX, BAK_X)
    shutil.copy2(CSV, BAK_C)
    print(f'xxx {BAK_X} / {BAK_C}')

#
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(hdr)
    for i, r in enumerate(body):
        if i not in remove_idx:
            ws.append(['' if c is None else c for c in r])
    tmp_x = XLSX + '.tmp'
    wb.save(tmp_x)
    os.replace(tmp_x, XLSX)

#
    kept = [r for i, r in enumerate(body) if i not in remove_idx]
    tmp_c = CSV + '.tmp'
    with io.open(tmp_c, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(hdr)
        for r in kept:
            w.writerow(['' if c is None else c for c in r])
    os.replace(tmp_c, CSV)
    print(f'xxxxxx CSV：{len(kept)} x')

if __name__ == '__main__':
    main()
