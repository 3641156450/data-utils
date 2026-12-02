# -*- coding: utf-8 -*-
"""2026-11-26 xxxxxxxxx(supervisorxxschoolxx + xxxxx)。

xx:
  1. xxx rg_contacts_deliver_60000.csv, is_mine(name/email/link/cat) xxxxx
  2. xxxx → data/deliver_removed_20261126.csv xx
  3. xxxx(rg_contacts_backup.csv)xx, xx(phone8x/xxx/email)x
     xxxx+xx10000 xxx, xxxxfilter + R3 xxxx
  4. xx CSV + XLSX(xxx, xx contacts xxxxxx)
  5. xxxx(xx/xx/xx) + xxxxxx

xx: python reclean_deliver_20261126.py [--apply]
  xx dry-run xxxx; --apply xxx
"""
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ban_rules
from daily_grow_backup import namekey, phone8  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
DELIV = os.path.join(DATA, 'rg_contacts_deliver_60000.csv')
POOL = os.path.join(DATA, 'rg_contacts_backup.csv')
MAIN = os.path.join(DATA, 'rg_contacts_main10000.csv')
REMOVED_LOG = os.path.join(DATA, 'deliver_removed_20261126.csv')
XLSX_OUT = os.path.join(DATA, 'rg_contacts_deliver_60000.xlsx')
TARGET = 60000

APPLY = '--apply' in sys.argv

# ---- xxxxx(xxx): xxxxxxx, xxxxxxxxxx ----
IND_BY_RULE = {
    'ban_rules.py:SCHOOL_20261126': 'education',
    'ban_rules.py:LISTED_20261126': 'listed',
    'ban_rules.py:CHAIN_20261124': 'xxx',
    'ban_rules.py:PLACEHOLDER_20261124': 'xxx',
}
KW_INDUSTRY = [
    ('xsource', re.compile(r'xsource|google\.com/maps', re.I)),
    ('medical', re.compile(r'med|x|x|x|med|med|x|xx|xx|xx|xx|xx|xx|xx|xmed|xx|'
                        r'clinic|dental|medical|healthcare|physio|pharmac|xx|xx|xx|xx|'
                        r'xx|xx|xx|xmed|xx|spa\b|massage|nursing|hospital', re.I)),
    ('law', re.compile(r'lawyer|lawyer|law|xlawyer|solicitor|barrister|legal|\blaw\b|law\s*firm', re.I)),
    ('education', re.compile(r'education|school|school|college|college|xx|xx|xx|xx|xx|xx|kindergarten|xxx|'
                        r'school|college|education|tutorial|xx|xx|academy|nursery|'
                        r'kindergarten|xx|xx|xx|institute', re.I)),
    ('association', re.compile(r'association|association|association|chamber|chamber|xx|xx|xx|xx|xx|xx|'
                        r'federation|chamber\b|foundation', re.I)),
    ('religion', re.compile(r'church|church|church|church|x|temple|temple|temple|xx|xx|xx|xxx|'
                        r'xx|seminary|gospel|xx|xxxxx', re.I)),
    ('parking', re.compile(r'parking|parking|parking|car\s*park', re.I)),
    ('finance', re.compile(r'bank|bank|\bbank\b|insurance|insurance|insurance|securities|securities|securit|investment|investment|'
                        r'investment|xaffairs|xx|finance|xx|xx|\bloan\b|forex|xx|xx|'
                        r'finance|\bcapital\b|insurance', re.I)),
    ('xxx', re.compile(r'7-?Eleven|xxx|xxx|McDonald|KFC|xxx|Starbucks|xxx|xxx|'
                          r'delifrance|genki|jollibee|xxx|Circle\s*K|xxx|yoshinoya|'
                          r"maxim'?s", re.I)),
    ('secretarycompany', re.compile(r'secretarial|secretary|secretary|companyxx|companyxx|company\s*registration', re.I)),
    ('governmentxx', re.compile(r'government|x\b|gov\.rg|hksar|xx|xx|xxx|xxx|legco|legco|'
                           r'councillor|councillor|civilaffairs|xx|xx|xx|post|xx', re.I)),
    ('listed', re.compile(r'publicco|listed|SEHK|xxx', re.I)),
]


def industry_of(rule_key, hit):
    if rule_key in IND_BY_RULE:
        return IND_BY_RULE[rule_key]
    text = str(hit)
    for ind, rex in KW_INDUSTRY:
        if rex.search(text):
            return ind
    return 'xx'


def load_csv(path):
    with open(path, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def row_mine(row):
    return ban_rules.is_mine(row.get('companyxx', ''), row.get('email', ''),
                             row.get('xsourcexx', ''), row.get('xx', ''))


def bad_quality(row):
    """R3 xxxx(xxxxxx): xxxxx/xx>=2/xxx8xx/xxxxx"""
    name = (row.get('companyxx') or '').strip()
    if not name or len(name) < 2:
        return 'xx/xx'
    if re.search(r'\d{8}', name):
        return 'xxphone'
    if re.search(r'(https?://|www\.|\.com|\.rg\b)', name, re.I):
        return 'xxxx'
    nk = namekey(name)
    if not nk or len(nk) < 2:
        return 'xxxxx'
    d8 = phone8(row.get('phone', ''))
    if len(d8) != 8 or d8[0] not in '23569':
        return 'phonexx'
    em = (row.get('email') or '').strip().lower()
    if em and not re.match(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', em):
        return 'emailxx'
    return None


def keys_of(row):
    d8 = phone8(row.get('phone', ''))
    em = (row.get('email') or '').strip().lower()
    nk = namekey((row.get('companyxx') or '').strip())
    return d8, nk, em


def main():
    # ---------- 1. xxxxxx ----------
    rows = load_csv(DELIV)
    print(f'[xx] xxx {len(rows)} x')
    mines = []          # (idx, row, rule, hit, industry)
    tally = {}
    for i, row in enumerate(rows):
        m = row_mine(row)
        if m:
            rule, hit = m
            ind = industry_of(rule, hit)
            tally[ind] = tally.get(ind, 0) + 1
            mines.append((i, row, rule, hit, ind))
    print(f'[xx] xxxx {len(mines)} | xxxxx:')
    for ind, n in sorted(tally.items(), key=lambda x: -x[1]):
        print(f'    {ind:<6} {n}')
#
    src_ban = sum(1 for _, r, _, h, ind in mines if ind == 'xsource')
    print(f'[xx] xsourcexx {src_ban} | listedxx {tally.get("listed", 0)} '
          f'| SiteG/yellowpagesxxxx '
          f'{sum(1 for _, _, _, h, ind in mines if ind == "xsource" and re.search(r"siteG|yp\.com|hkt", str(h), re.I))}')

    # ---------- 2. xx ----------
    mine_idx = {i for i, *_ in mines}
    keep = [row for i, row in enumerate(rows) if i not in mine_idx]
    need = TARGET - len(keep)
    print(f'[xx] x {len(keep)} x, xxx {need} xxx {TARGET}')

    if not APPLY:
        print('[xx] dry-run xxx; x --apply xxxx+xx+xx')
        return 0

    # ---------- 3. xx ----------
    d8s, nks, ems = set(), set(), set()
    for row in keep:
        d8, nk, em = keys_of(row)
        if d8:
            d8s.add(d8)
        if nk:
            nks.add(nk)
        if em:
            ems.add(em)
    for row in load_csv(MAIN):
        d8, nk, em = keys_of(row)
        if d8:
            d8s.add(d8)
        if nk:
            nks.add(nk)
        if em:
            ems.add(em)
    pool = load_csv(POOL)
    print(f'[xx] x {len(pool)} x, xx phone{len(d8s)}/xxx{len(nks)}/email{len(ems)}')
    picked, pool_mine, pool_dup, pool_q = [], 0, 0, 0
    for row in pool:
        if len(picked) >= need:
            break
        m = row_mine(row)
        if m:
            pool_mine += 1
            continue
        q = bad_quality(row)
        if q:
            pool_q += 1
            continue
        d8, nk, em = keys_of(row)
        if (d8 and d8 in d8s) or (nk and nk in nks) or (em and em in ems):
            pool_dup += 1
            continue
        picked.append(row)
        if d8:
            d8s.add(d8)
        if nk:
            nks.add(nk)
        if em:
            ems.add(em)
    print(f'[xx] xx {len(picked)} | xxxx {pool_mine} | xx {pool_q} | xxx {pool_dup}')
    if len(picked) < need:
        print(f'[xx] xxxx: xx {need - len(picked)} x, xxxxxxx')
    final = keep + picked

    # ---------- 4. xx CSV + XLSX (xxx) ----------
    fields = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']
    tmp = DELIV + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(final)
    os.replace(tmp, DELIV)
    print(f'[xx] {DELIV} ({len(final)} x)')

    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(fields)
    for row in final:
        ws.append([row.get(c, '') for c in fields])
    tmpx = XLSX_OUT + '.tmp'
    wb.save(tmpx)
    os.replace(tmpx, XLSX_OUT)
    print(f'[xx] {XLSX_OUT}')

#
    with open(REMOVED_LOG, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['companyxx', 'phone', 'datasource', 'xx', 'xx', 'xx'])
        for _, row, rule, hit, ind in mines:
            w.writerow([row.get('companyxx'), row.get('phone'), row.get('datasource'),
                        rule, hit, ind])
    print(f'[xx] {REMOVED_LOG}')

    # ---------- 5. xxxx ----------
    for rnd in (1, 2, 3):
        m1 = sum(1 for row in final if row_mine(row))
        seen_d8, seen_nk, seen_em, dups = set(), set(), set(), 0
        qbad = 0
        for row in final:
            d8, nk, em = keys_of(row)
            if (d8 and d8 in seen_d8) or (nk and nk in seen_nk) or (em and em in seen_em):
                dups += 1
            if d8:
                seen_d8.add(d8)
            if nk:
                seen_nk.add(nk)
            if em:
                seen_em.add(em)
            if bad_quality(row):
                qbad += 1
        print(f'[xxR{rnd}] xx {m1} | xxxxxx {dups} | xx {qbad}')
        if m1 == 0 and dups == 0 and qbad == 0:
            print(f'[xxR{rnd}] xx, x {rnd} xxx')
            break
    print(f'[xx] xx {len(final)} x | xx {len(mines)} | xx {len(picked)}')
    return 0 if len(final) == TARGET else 1


if __name__ == '__main__':
    sys.exit(main())
