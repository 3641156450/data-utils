# -*- coding: utf-8 -*-
"""xx 1 xxxxx(2026-12-02) —— xsourcexx + xxxx + Excel/CSV xx.
xx: xsourcexxx -> xsourcexxxxxxxxxx; xxxxxxx/xxx, xxxxxx, xxxx1.
xx: python -X utf8 make_delivery_20261202.py [--n 10000] [--out-dir ../../]
xx: xxxx_10000_20261202.csv / .xlsx x --out-dir, xxxsourcexx.
"""
import argparse
import csv
import os
import sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from suppression_filter import (build_suppression, filter_rows, load_known_sources,
                                 HISTORY, DATA, FIELDS, phone8)
from openpyxl import Workbook

DELIVER_60000 = os.path.join(DATA, 'rg_contacts_deliver_60000.csv')
POOL = os.path.join(DATA, 'rg_contacts_backup.csv')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=10000, help='xxxx, xx 10000')
    ap.add_argument('--input', default=POOL, help='xxx CSV')
    ap.add_argument('--out-dir', default=os.path.abspath(os.path.join(BASE, '..')),
                    help='xxxx, xx deliverables/')
    ap.add_argument('--history', default=HISTORY)
    ap.add_argument('--known-source-file', default=DELIVER_60000)
    args = ap.parse_args()

    rows = list(csv.DictReader(open(args.input, encoding='utf-8-sig')))
    print(f'xxx {len(rows)} x')

#
    known = load_known_sources(args.known_source_file)
    new = [r for r in rows if (r.get('datasource') or '').strip() not in known]
    old = [r for r in rows if (r.get('datasource') or '').strip() in known]
    print(f'xsource {len(new)} / xsource {len(old)} (xsourcexx: {sorted(known)})')

#
    ordered = new + old
    sup = build_suppression(args.history)

#
    kept_all, _ = filter_rows(ordered, sup, log=lambda s: print(s))
    new_kept = sum(1 for r in kept_all if (r.get('datasource') or '').strip() not in known)
    print(f'xxxxxx {len(kept_all)} (xxxsource {new_kept})')

    if len(kept_all) < args.n:
        print(f'[xx] xxxxx {len(kept_all)} < xx {args.n}, xxxxxxx')
        kept = kept_all
    else:
        kept = kept_all[:args.n]

#
    src = Counter((r.get('datasource') or '').strip() for r in kept)
    n_new = sum(n for s, n in src.items() if s not in known)
    print(f'\n=== xxx {len(kept)} x | xsource {n_new} ({n_new/len(kept)*100:.1f}%) / xsource {len(kept)-n_new} ===')
    for s, c in src.most_common():
        print(f'  {"xsource" if s not in known else "xsource"} {c:6}  {s}')

#
#
    # rescreen_delivery.classify xxx(8xxxxxxx)xxxx。
    import boss_rules
    from rescreen_delivery_20261202 import classify
    ok_rules, issues = boss_rules.audit()
    if not ok_rules:
        print('[xxxxxx] ' + '; '.join(issues))
        raise SystemExit(3)
    sup_check = build_suppression(args.history)
    seen_p, seen_n = set(), set()
    bad_rows = []
    for r in kept:
        hit = classify(r, seen_p, seen_n, sup_check)
        if hit:
            bad_rows.append((hit[0], r.get('companyxx', '')))
        else:
            seen_p.add(phone8(r.get('phone', '')))
            nk = boss_rules.company_key(r.get('companyxx', ''))
            if nk and len(nk) >= 3:
                seen_n.add(nk)
    print(f'xxxxx(8x): xx {len(bad_rows)} / x {len(kept)-len(bad_rows)}')
    for reason, name in bad_rows[:10]:
        print(f'  xx {reason}: {name[:30]}')
    if bad_rows:
        print('[xx] xxxxxxxxx, xxxxxx rescreen_delivery xfilter')

#
    os.makedirs(args.out_dir, exist_ok=True)
    csv_path = os.path.join(args.out_dir, 'xxxx_10000_20261202.csv')
    xlsx_path = os.path.join(args.out_dir, 'xxxx_10000_20261202.xlsx')
    fields = list(kept[0].keys()) if kept else FIELDS

    tmp = csv_path + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(kept)
    os.replace(tmp, csv_path)

    wb = Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(fields)
    for r in kept:
        ws.append([r.get(k, '') for k in fields])
    ws.freeze_panes = 'A2'
    widths = {'companyxx': 34, 'phone': 16, 'numberxx': 12, 'email': 30,
              'datasource': 14, 'xsourcexx': 46, 'xx': 20}
    from openpyxl.utils import get_column_letter
    for i, k in enumerate(fields, 1):
        ws.column_dimensions[get_column_letter(i)].width = widths.get(k, 16)
    wb.save(xlsx_path)

    print(f'\nxx -> {csv_path}')
    print(f'xx -> {xlsx_path}')


if __name__ == '__main__':
    main()
