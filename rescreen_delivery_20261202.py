# -*- coding: utf-8 -*-
"""x 1 xxxxxxsupervisor 8 xxxxxxfilter + xxxxx, xxxxx.
xxxx ../xxxx_10000_20261202.xlsx; xxxxxx.
xx:
  rescreen_kept_20261202.csv / .xlsx      xxx
  rescreen_removed_20261202.csv           xxxx(xxxxx/xxx)
  stdout                                  xxxx
xx: python -X utf8 rescreen_delivery_20261202.py [--input XLSX] [--out-dir DIR]
"""
import argparse
import csv
import os
import re
import sys
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import ban_rules
import boss_rules  # supervisorxxxxxxsource(8xxx/18xsource/25xx/xxxx)
from suppression_filter import build_suppression, phone8, namekey, load_known_sources, HISTORY, DATA
from phone_e164 import phone_status
from openpyxl import Workbook, load_workbook

DELIVER_60000 = os.path.join(DATA, 'rg_contacts_deliver_60000.csv')
BANNED_SITES = boss_rules.BANNED_SITES_18  # xxxxsource, xxxx hardcode
company_key = boss_rules.company_key       # companyxxx(x2x)xsourcexxxxx
PHONE_RE = re.compile(r'^[+]?[0-9()\-\s]{7,20}$')
MAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def read_xlsx(path):
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    it = ws.values
    head = [str(h) for h in next(it)]
    rows = [dict(zip(head, ['' if v is None else str(v) for v in r])) for r in it]
    wb.close()
    return head, rows


def classify(row, seen_phone, seen_name, suppression):
    """xxxxxx (xx, xxx) x None(xx). xxxxxxxx."""
    name = row.get('companyxx', '')
    phone = row.get('phone', '')
    mail = row.get('email', '')
    link = row.get('xsourcexx', '')
    cat = row.get('xx', '')

#
    if not phone8(phone):
        return ('R3phonex', '')
#
    res = ban_rules.is_mine(name, mail, link, cat)
    if res:
        return ('R1xxx/xsource', f'{res[0]} xx[{res[1]}]')
#
    lk = link.lower()
    for site in BANNED_SITES:
        if site in lk:
            return ('R1xsourcex', site)
#
    if phone8(phone) in suppression:
        return ('R2xxxxxxx', phone8(phone))
#
    if phone8(phone) in seen_phone:
        return ('R2xxxx', phone8(phone))
#
#
    nk = company_key(name)
    if nk and len(nk) >= 3 and nk in seen_name:
        return ('R2xxxx', nk)
#
    if not PHONE_RE.match(phone):
        return ('R3phonexx', phone)
    ok, _, why = phone_status(phone)
    if not ok:
        return ('R3 E164xxxxx', why)
#
    if mail and not MAIL_RE.match(mail):
        return ('R3emailxx', mail)
#
    if re.search(r'https?://|www\.|\.com|\.rg', name, re.I):
        return ('R3xxxx', name[:40])
    if re.search(r'(?<!\d)\d{8}(?!\d)', name):
        return ('R3xx8xphone', name[:40])
    if len(name.strip()) < 2:
        return ('R3xxxx', name)
    return None


def write_csv(path, head, rows):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=head, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def write_xlsx(path, head, rows):
    wb = Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(head)
    for r in rows:
        ws.append([r.get(k, '') for k in head])
    ws.freeze_panes = 'A2'
    widths = {'companyxx': 34, 'phone': 16, 'numberxx': 12, 'email': 30,
              'datasource': 14, 'xsourcexx': 46, 'xx': 20}
    from openpyxl.utils import get_column_letter
    for i, k in enumerate(head, 1):
        ws.column_dimensions[get_column_letter(i)].width = widths.get(k, 16)
    wb.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', default=os.path.abspath(os.path.join(BASE, '..', 'xxxx_10000_20261202.xlsx')))
    ap.add_argument('--out-dir', default=BASE)
    ap.add_argument('--history', default=HISTORY)
    args = ap.parse_args()

#
    ok, issues = boss_rules.audit()
    if not ok:
        print('[xxxxxx] ' + '; '.join(issues))
        sys.exit(3)
    print('[xxxx] xx: 8xxx/18xsource/25xx/7xx')

    head, rows = read_xlsx(args.input)
    print(f'xx {os.path.basename(args.input)}: {len(rows)} x | xx {head}')

    sup = build_suppression(args.history)
    print(f'xxx: xx {len(sup.phones)} + xx {len(sup.hashes)} x')

    kept, removed = [], []
    seen_phone, seen_name = set(), set()
    reason_cnt = Counter()
    for r in rows:
        hit = classify(r, seen_phone, seen_name, sup)
        if hit:
            reason, token = hit
            removed.append({**r, 'xxxx': reason, 'xxx': token})
            reason_cnt[reason] += 1
        else:
            kept.append(r)
            seen_phone.add(phone8(r.get('phone', '')))
            nk = company_key(r.get('companyxx', ''))
            if nk and len(nk) >= 3:
                seen_name.add(nk)

    print('\n===== xxxxxx =====')
    for reason, n in reason_cnt.most_common():
        print(f'  {n:5}  {reason}')
    print(f'  xxxx {len(removed)} | xx {len(kept)}')

#
    known = load_known_sources(DELIVER_60000)
    src = Counter((r.get('datasource') or '').strip() for r in kept)
    n_new = sum(n for s, n in src.items() if s not in known)
    print(f'\n===== xxsourcexx: xsource {n_new} / xsource {len(kept)-n_new} =====')
    for s, c in src.most_common():
        print(f'  {"xsource" if s not in known else "xsource"} {c:6}  {s}')

    os.makedirs(args.out_dir, exist_ok=True)
    kept_csv = os.path.join(args.out_dir, 'rescreen_kept_20261202.csv')
    kept_xlsx = os.path.join(args.out_dir, 'rescreen_kept_20261202.xlsx')
    rm_csv = os.path.join(args.out_dir, 'rescreen_removed_20261202.csv')
    write_csv(kept_csv, head, kept)
    write_xlsx(kept_xlsx, head, kept)
    write_csv(rm_csv, head + ['xxxx', 'xxx'], removed)
    print(f'\nxx {kept_csv} ({len(kept)})')
    print(f'xx {kept_xlsx} ({len(kept)})')
    print(f'xx {rm_csv} ({len(removed)})')


if __name__ == '__main__':
    main()
