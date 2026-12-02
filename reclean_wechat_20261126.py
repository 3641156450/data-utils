# -*- coding: utf-8 -*-
"""xxxxxx rg_contacts_deliver_60000.xlsx(WeChat x): xx→xx→xxx。

xx: python reclean_wechat_20261126.py
"""
import csv
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import openpyxl  # noqa: E402
import ban_rules  # noqa: E402
from daily_grow_backup import namekey, phone8  # noqa: E402
from reclean_deliver_20261126 import (bad_quality, keys_of, row_mine)  # noqa: E402

SRC = r'<WECHAT_DIR>\rg_contacts_deliver_60000.xlsx'
OUT = r'<DESKTOP_DIR>\rg_contacts_deliver_60000.xlsx'
POOL = os.path.join(BASE, 'data', 'rg_contacts_backup.csv')
MAIN = os.path.join(BASE, 'data', 'rg_contacts_main10000.csv')
REMOVED_LOG = os.path.join(BASE, 'data', 'deliver_removed_20261126.csv')
TARGET = 60000
FIELDS = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']


def load_xlsx(path):
    wb = openpyxl.load_workbook(path, read_only=True)
    ws = wb[wb.sheetnames[0]]
    rows = []
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i == 0:
            continue
        rows.append({FIELDS[j]: ('' if v is None else str(v).strip())
                     for j, v in enumerate(row[:len(FIELDS)])})
    wb.close()
    return rows


def main():
    rows = load_xlsx(SRC)
    print(f'[xx] {SRC} -> {len(rows)} x')

#
    mines, tally, keep = [], {}, []
    for row in rows:
        m = row_mine(row)
        if m:
            rule, hit = m
            ind = {'ban_rules.py:SCHOOL_20261126': 'education',
                   'ban_rules.py:EDU_GAP_20261126B': 'education',
                   'ban_rules.py:EMAIL_DOMAIN_20261126B': 'xxemail(org/edu/gov.example)',
                   'ban_rules.py:LISTED_20261126': 'listed',
                   'ban_rules.py:LISTED_B_20261126B': 'listed',
                   'ban_rules.py:MED_GAP_20261126B': 'medical',
                   'ban_rules.py:LAW_GAP_20261126B': 'law',
                   'ban_rules.py:ASSOC_GAP_20261126B': 'association',
                   'ban_rules.py:REL_GAP_20261126B': 'religion',
                   'ban_rules.py:PARK_GAP_20261126B': 'parking',
                   'ban_rules.py:FIN_GAP_20261126B': 'finance',
                   'ban_rules.py:CHAIN_GAP_20261126B': 'xxx',
                   'ban_rules.py:CORPSVC_GAP_20261126B': 'secretary/xx',
                   'ban_rules.py:GOV_GAP_20261126B': 'governmentxx',
                   'ban_rules.py:SRC_GAP_20261126B': 'xsource'}.get(rule, 'xx')
            if ind == 'xx':
                ind = 'xxxx'
            tally[ind] = tally.get(ind, 0) + 1
            mines.append((row, rule, hit, ind))
        else:
            keep.append(row)
    print(f'[xx] xx {len(mines)} x | xx: {tally}')

#
    seen_em, em_dups, nk_junk = set(), [], []
    keep2 = []
    for row in keep:
        em = (row.get('email') or '').strip().lower()
        nk = namekey((row.get('companyxx') or '').strip())
        if em and em in seen_em:
            em_dups.append((row, 'emailxxxx', em, 'xx'))
            continue
        if em:
            seen_em.add(em)
        if not nk or len(nk) < 2:
            nk_junk.append((row, 'xxxxx', nk or 'x', 'xx'))
            continue
        keep2.append(row)
    print(f'[xx] xxemailxxxx {len(em_dups)} | xxxxxxx {len(nk_junk)} | x {len(keep2)}')
    mines += em_dups + nk_junk
    keep = keep2

#
    need = TARGET - len(keep)
    d8s, nks, ems = set(), set(), set()
    for row in keep:
        d8, nk, em = keys_of(row)
        if d8:
            d8s.add(d8)
        if nk:
            nks.add(nk)
        if em:
            ems.add(em)
    for row in csv.DictReader(open(MAIN, encoding='utf-8-sig')):
        d8, nk, em = keys_of(row)
        if d8:
            d8s.add(d8)
        if nk:
            nks.add(nk)
        if em:
            ems.add(em)
    picked, pool_mine, pool_dup, pool_q = [], 0, 0, 0
    for row in csv.DictReader(open(POOL, encoding='utf-8-sig')):
        if len(picked) >= need:
            break
        if row_mine(row):
            pool_mine += 1
            continue
        if bad_quality(row):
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
    print(f'[xx] x {need} | xx {len(picked)} | xxxx {pool_mine} | '
          f'xx {pool_q} | xxx {pool_dup}')
    final = keep + picked

#
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(FIELDS)
    for row in final:
        ws.append([row.get(c, '') for c in FIELDS])
    tmp = OUT + '.tmp'
    wb.save(tmp)
    os.replace(tmp, OUT)
    print(f'[xx] {OUT} ({len(final)} x)')

#
    with open(REMOVED_LOG, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['companyxx', 'phone', 'datasource', 'xx', 'xx', 'xx'])
        for row, rule, hit, ind in mines:
            w.writerow([row.get('companyxx'), row.get('phone'), row.get('datasource'),
                        rule, hit, ind])
    print(f'[xx] {REMOVED_LOG}')

#
#
    ok = False
    for rnd in (1, 2, 3):
        m1 = sum(1 for row in final if row_mine(row))
        sd, se, d_ph, d_em, qbad = set(), set(), 0, 0, 0
        nk_seen, d_nk = set(), 0
        for row in final:
            d8, nk, em = keys_of(row)
            if d8:
                if d8 in sd:
                    d_ph += 1
                else:
                    sd.add(d8)
            if em:
                if em in se:
                    d_em += 1
                else:
                    se.add(em)
            if nk:
                if nk in nk_seen:
                    d_nk += 1
                else:
                    nk_seen.add(nk)
            if bad_quality(row):
                qbad += 1
        print(f'[xxR{rnd}] xx {m1} | phonexx {d_ph} | emailxx {d_em} '
              f'| xxxxx {d_nk}(xxxx) | xx {qbad}')
        if m1 == 0 and d_ph == 0 and d_em == 0 and qbad == 0:
            print(f'[xxR{rnd}] xxxx')
            ok = True
            break
    print(f'[xx] xx {len(final)} x | xx {len(mines)} | xx {len(picked)}')
    return 0 if ok and len(final) == TARGET else 1


if __name__ == '__main__':
    sys.exit(main())
