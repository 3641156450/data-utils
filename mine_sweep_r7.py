# -*- coding: utf-8 -*-
"""
mine_sweep_r7.py — x 7 xxx(xxxx)
A. xxxxxxxx + xxmedical/religion/lawxxx(therapy/counsel/seminary/parish/mosque/xxx...)xxx
B. xxxx: xxxxx SiteA xxxxxxxsourcex, xx HTTP 200 + phonexxxxx
   (associationsourcexxxxxxxx, xxxx)
xx: python mine_sweep_r7.py [--sample N] [--no-live]
"""
import csv
import os
import random
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

# ---- A. x 7 xxx: xxxx + xxxxxxxxxx ----
R7_SIMP = re.compile(
#
    r'hospital|clinic|medical|xmed|pharma|medx|dentist|xx|xx|xx|xx|xx|xx|xxx|xx|'
    r'xx|xx|xx|xx|xx|checkup|xx|xx|xx|xx|xx|xhospital|xxx|'
#
    r'lawyer|law|xxx|'
#
    r'school|education|training|university|college|xxx|xx|xx|'
#
    r'church|temple|church|xxx|'
#
    r'bank|insurance|securities|finance|xx|credit|xx|xx|xx|xx|xx|xx|xx|'
#
    r'secretary|companyxx|xxxx|'
#
    r'government|civilaffairs|xx|association|chamber|xx|xxx|xx|fundx', re.I)
R7_EN = re.compile(
    r'\btherap(y|ist)\b|osteopath|psychotherap|psycholog|counsell?ing|counsel(?:l?or)\b|'
    r'seminar(y|ies)\b|theologic|diocesan|parish\b|mosque|gurdwara|\bshrine\b|'
    r'xxx|xxx|xxx|xxx|xx|xx|'
    r'\bsurgery\b(?!.*engineer)|surgeon|'
    r'\bmidwife|veterinar|vet clinic|'
    r'\bspa\b(?!ce)|massage\b|xxx(?!.*xx)', re.I)
R7_KEEP = re.compile(
    r'xx|xx|x|xx|xx|xx|mfg|mfg|xx|xx|xx|xx|xx|xx|'
    r'Thermometer|Thermal|Thermostat|Spa\s*(?:Sauna|Steam|Pool|Cover|Filtration)|'
    r'Counseling.*mfg| bathroom|Bathroom|Kitchens?|Furniture|Hardware|Packaging|'
    r'Semiconductor|xxx|xxx|Parish.*steel|Surgery.*Lab|'
    r'xxx|xxx|xxxx|xxxx|xxxx|xx', re.I)


def static_sweep(rows, label):
    mines = []
    for r in rows:
        name = r['companyxx']
        if R7_KEEP.search(name):
            continue
        hit = R7_SIMP.search(name)
        if hit:
            mines.append((r, f'xx {hit.group(0)}'))
            continue
        hit = R7_EN.search(name)
        if hit:
            mines.append((r, f'xx/xx {hit.group(0)}'))
    print(f'[{label}] R7 xxxx: {len(mines)}')
    for r, w in mines:
        print(f'  - {w} | {r["companyxx"][:45]} | {r["phone"]}')
    return mines


# ---- B. xxxx ----
def live_check(main, sample_n):
    from curl_cffi import requests as creq
    siteA_rows = [r for r in main if 'siteA' in (r['datasource'] or '').lower()]
    assoc_rows = [r for r in main if 'siteA' not in (r['datasource'] or '').lower()]
    random.seed(20261120)
    picks = random.sample(siteA_rows, min(sample_n, len(siteA_rows)))
    picks += random.sample(assoc_rows, min(max(5, sample_n // 5), len(assoc_rows)))
    print(f'\n[live] xxxx {len(picks)} x (SiteA {min(sample_n,len(siteA_rows))} + association {len(picks)-min(sample_n,len(siteA_rows))})')
    ok = fail_net = fail_phone = 0
    fails = []
    for r in picks:
        url = r['xsourcexx']
        d8 = re.sub(r'\D', '', r['phone'])
        if d8.startswith('852'):
            d8 = d8[3:]
        tel_variants = [d8, f'{d8[:4]} {d8[4:]}', f'+852 {d8[:4]} {d8[4:]}',
                        f'(852) {d8[:4]} {d8[4:]}', f'852{d8}']
        try:
            resp = creq.get(url, impersonate='chrome', timeout=25)
            if resp.status_code != 200:
                fail_net += 1
                fails.append((r, f'HTTP {resp.status_code}'))
                continue
            html = resp.text
            found = any(v in html for v in tel_variants)
            if found:
                ok += 1
            else:
                fail_phone += 1
                fails.append((r, 'phonexxxxxx'))
        except Exception as e:
            fail_net += 1
            fails.append((r, f'xxxx {type(e).__name__}'))
    print(f'[live] xx: phonexxxx {ok} | xxxx {fail_net} | phonexxx {fail_phone}')
    for r, why in fails:
        print(f'  - {why} | {r["companyxx"][:35]} | {r["phone"]} | {r["xsourcexx"][:60]}')
    return ok, fail_net, fail_phone, fails


def main():
    no_live = '--no-live' in sys.argv
    sample_n = 40
    if '--sample' in sys.argv:
        sample_n = int(sys.argv[sys.argv.index('--sample') + 1])

    main = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_main10000.csv'), encoding='utf-8-sig')))
    bak = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_backup.csv'), encoding='utf-8-sig')))

    m1 = static_sweep(main, 'xx')
    m2 = static_sweep(bak, 'xxx')

    live_res = None
    if not no_live:
        live_res = live_check(main, sample_n)

#
    if m1 or m2:
        mine_ids = set()
        for r, _ in m1 + m2:
            mine_ids.add((r['companyxx'], r['phone']))
        main = [r for r in main if (r['companyxx'], r['phone']) not in mine_ids]
        bak = [r for r in bak if (r['companyxx'], r['phone']) not in mine_ids]
        need = 10000 - len(main)
        if need > 0:
            bak_sorted = sorted(bak, key=lambda r: (0 if r['email'].strip() else 1,
                                                    0 if r['numberxx'] == 'xx' else 1))
            main += bak_sorted[:need]
            bak = bak_sorted[need:]
            print(f'\n[fix] xxxx {need} x')

        def nk(s):
            return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())
        seen_ph, seen_nk = set(), set()
        fm, fb = [], []
        for r in main:
            d8 = re.sub(r'\D', '', r['phone'])[-8:]
            k = nk(r['companyxx'])
            if d8 in seen_ph or (k and k in seen_nk):
                fb.append(r); continue
            seen_ph.add(d8); seen_nk.add(k) if k else None
            fm.append(r)
        for r in bak:
            d8 = re.sub(r'\D', '', r['phone'])[-8:]
            k = nk(r['companyxx'])
            if d8 in seen_ph or (k and k in seen_nk):
                continue
            seen_ph.add(d8); seen_nk.add(k) if k else None
            fb.append(r)
        from openpyxl import Workbook
        for rows_, xp, cp in ((fm, 'rg_contacts_main10000.xlsx', 'rg_contacts_main10000.csv'),
                              (fb, 'rg_contacts_backup.xlsx', 'rg_contacts_backup.csv')):
            with open(os.path.join(BASE, 'data', cp), 'w', encoding='utf-8-sig', newline='') as f:
                w = csv.DictWriter(f, fieldnames=HEAD)
                w.writeheader()
                for r in rows_:
                    w.writerow({k: r[k] for k in HEAD})
            wb = Workbook(); ws = wb.active; ws.title = 'contacts'; ws.append(HEAD)
            for r in rows_:
                ws.append([r[k] for k in HEAD])
            wb.save(os.path.join(BASE, 'data', xp))
        print(f'[fix] xxx: xx {len(fm)} | xx {len(fb)}')


if __name__ == '__main__':
    main()
