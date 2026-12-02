# -*- coding: utf-8 -*-
"""
x11xxx：finance/xxxxxxxxxx（xxxxxx：SFC xx / xxxxxx）
  - ARA Asset Management (Prosperity) — SFC xx AMP603，xxREITxxx
  - Asp Asset Management (RG) — xxxx
  - Descartes Global Asset Management — SFC x9xxxxx（xxx）
  - Oberweis Asset Management (Asia) — SFC xx APW674，xxxx
  - Firstrade Investments — xxxxsecurities，xxxx
  - Preferred Investment Advisors RG — SFC xxinvestmentxx，2907-6889 xx
  - Value Research Investing Management — investmentxx
  - Chief (RG) Wealth Management — xxxx
  - Dazzling Sky Assets — xxxx
  - Nine Peaks Capital Management (Asia) — xxxx
  - Infinity Capital Corp (Asia) — investmentxx

xx（xxxxx/xfinance）：Sun Xi Ventures(xxxx)、Financial Times(xx)、
  International Asset Systems(xxxx)、Capital Fur/Clothing/Metal(xxxx)、
  xxx "XX Investment Ltd" investmentxx/xxxx。

xx:
  python remove_finance_round11.py            # dry-run
  python remove_finance_round11.py --apply     # xxxxx + xx CSV
"""
import argparse, csv, io, os, re, shutil, sys
import openpyxl
sys.stdout.reconfigure(encoding='utf-8')

XLSX = 'data/contacts_data.xlsx'
CSV = 'data/contacts_data.csv'
BAK_X = 'data/contacts_data.before_round11.xlsx'
BAK_C = 'data/contacts_data.before_round11.csv'

#
TARGETS = [
    ('85221690523', 'ARA Asset Mgt'),
    ('85221690683', 'Asp Asset Mgt'),
    ('85221512171', 'Descartes Global Asset Mgt'),
    ('85222342900', 'Oberweis Asset Mgt'),
    ('85224182280', 'Firstrade Investments'),
    ('85229076889', 'Preferred Investment Adviors'),
    ('85261933383', 'Value Research Investing Management'),
    ('85227446600', 'Chief (Hk) Wealth Managment'),
    ('85228042000', 'Dazzling Sky Assets'),
    ('85228694296', 'Nine Peaks Capital Mgt'),
    ('85225094108', 'Infinity Capital Corp'),
]

def dg(s):
    return re.sub(r'\D', '', str(s or ''))

def load():
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    rows = [list(r[:6]) for r in wb['contacts'].iter_rows(values_only=True)]
    wb.close()
    hdr = rows[0]
    body = [r for r in rows[1:] if any(c is not None and str(c).strip() != '' for c in r)]
    return hdr, body

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    hdr, body = load()
    print(f'xxxx {len(body)}')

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

    shutil.copy2(XLSX, BAK_X)
    shutil.copy2(CSV, BAK_C)
    print(f'xxx {BAK_X} / {BAK_C}')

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
