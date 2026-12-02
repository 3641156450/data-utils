# -*- coding: utf-8 -*-
"""
mine_sweep_r7b.py — x 7 xxx: xxxxxxxxxxx
xx: insurance/xx(lululemon/Metlife/insurancex)、xxx(xx/directory)、religionxx(broadcast/xx)、
xxtraining(golf/tennis/swimming/sports club)、xxeducation(camp)、
xxx harvest_siteA xxxxxxxxxxxx(xxxxxx+phonexx)。
xx: python mine_sweep_r7b.py [--sample N] [--no-live]
"""
import csv
import os
import random
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

R7B = re.compile(
#
    r'lululemon|metlife|aflac|allianz|generali|tokio marine|fubon|transamerica|'
    r'zurich(?!.*xx)|aviva|sun life|xx|xx|xx|xx|xx|'
#
    r'xx$|xx$|\bdirectory\b|xx$|xx$|xx$'
#
    r'broadca|xx|xx|'
#
    r'\bgolf\b|\btennis\b|swimming\b|swim school|xxx|xxx|xx|xx|'
    r'xx|xx|xx|xxx|xx(?!xx)|'
#
    r'\bcamp\b(?!ing|site|us)', re.I)
R7B_KEEP = re.compile(
    r'xx|xx|xx|xx|xx|mfg|mfg|xx|xx|xx|'
    r'Golf.*(?:Equipment|Club Manufacturer|Goods|Bags?)|xx|xx|xx|'
    r' swimming pool|xx|Swimming Pool|Pool Equipment|'
    r'Camp(?:ing|us)|xx|xx|xx|xx|'
    r'xx|xx|Broadcasting Equipment|xxxx|xxxx|'
    r'Thermometer|xxx|xxx|'
#
    r'Zurich\s*(?:Watch)|Watch\s*Co|xxx|Table Tennis (?:Shop|World)|'
    r'xxxxxx|xxxxxx|xxxxx|xxxxx', re.I)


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


def is_mine(r):
    name = r['companyxx']
    if R7B_KEEP.search(name):
        return None
    hit = R7B.search(name)
    return hit.group(0) if hit else None


def live_check(main, sample_n):
    """xxxxxxxxxx: xx curl_cffi xx + fetch(u, sess) xxx ALTCHA"""
    sys.path.insert(0, BASE)
    import importlib
    from curl_cffi import requests as creq
    import harvest_siteA as hf
    importlib.reload(hf)
    import warnings
    warnings.filterwarnings('ignore')
    import urllib3
    urllib3.disable_warnings()

    siteA_rows = [r for r in main if 'siteA' in (r['datasource'] or '').lower()]
    assoc_rows = [r for r in main if 'siteA' not in (r['datasource'] or '').lower()]
    random.seed(20261121)
    picks = random.sample(siteA_rows, min(sample_n, len(siteA_rows)))
    picks += random.sample(assoc_rows, min(max(5, sample_n // 5), len(assoc_rows)))
    print(f'\n[live-2] xxxxxx {len(picks)} x')
    sess = creq.Session(impersonate='chrome')
    ok = dead = mismatch = 0
    fails = []
    for r in picks:
        url = r['xsourcexx']
        d8 = re.sub(r'\D', '', r['phone'])
        if d8.startswith('852'):
            d8 = d8[3:]
        variants = [d8, f'{d8[:4]} {d8[4:]}', f'+852 {d8[:4]} {d8[4:]}']
        try:
            html = hf.fetch(url, sess)
            if html is None:
                dead += 1
                fails.append((r, 'xxxxxx/404'))
                continue
            if any(v in html for v in variants):
                ok += 1
            else:
                mismatch += 1
                fails.append((r, 'phonexxxx'))
        except Exception as e:
            dead += 1
            fails.append((r, f'{type(e).__name__}: {str(e)[:60]}'))
    print(f'[live-2] xx: phonexx {ok} | xxxx {dead} | phonexxx {mismatch}')
    for r, why in fails:
        print(f'  - {why} | {r["companyxx"][:35]} | {r["phone"]} | {r["xsourcexx"][:60]}')
    return ok, dead, mismatch


def main():
    no_live = '--no-live' in sys.argv
    sample_n = 40
    if '--sample' in sys.argv:
        sample_n = int(sys.argv[sys.argv.index('--sample') + 1])

    main = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_main10000.csv'), encoding='utf-8-sig')))
    bak = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_backup.csv'), encoding='utf-8-sig')))

    m1 = [(r, is_mine(r)) for r in main]
    m1 = [(r, w) for r, w in m1 if w]
    m2 = [(r, is_mine(r)) for r in bak]
    m2 = [(r, w) for r, w in m2 if w]
    print(f'R7B xxxx: xx {len(m1)} | xxx {len(m2)}')
    for r, w in m1 + m2:
        print(f'  - {w} | {r["companyxx"][:45]} | {r["phone"]}')

    if m1 or m2:
        ids = set((r['companyxx'], r['phone']) for r, _ in m1 + m2)
        main = [r for r in main if (r['companyxx'], r['phone']) not in ids]
        bak = [r for r in bak if (r['companyxx'], r['phone']) not in ids]
        need = 10000 - len(main)
        if need > 0:
            bs = sorted(bak, key=lambda r: (0 if r['email'].strip() else 1,
                                            0 if r['numberxx'] == 'xx' else 1))
            main += bs[:need]
            bak = bs[need:]
            print(f'[fix] xxxx {need} x')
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
        print(f'[fix] xxx: xx {len(fm)} | xx {len(fb)}')
        main = fm

    if not no_live:
        live_check(main, sample_n)


if __name__ == '__main__':
    main()
