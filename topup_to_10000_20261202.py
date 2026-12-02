# -*- coding: utf-8 -*-
"""xxxfilterx 9946 xxxx 10000: xxxxxxxxxxx, xxxxxxx.
xx: ../xxx_9946_xxfilter_20261202.csv + data/rg_contacts_backup.csv
xx: ../xxx_10000_xx_20261202.csv / .xlsx (xxxxxx, xxxx)
xx: python -X utf8 topup_to_10000_20261202.py [--target 10000]
"""
import argparse, csv, os, re, sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from rescreen_delivery_20261202 import classify, company_key
from suppression_filter import build_suppression, phone8, load_known_sources, DATA, FIELDS
from openpyxl import Workbook

POOL = os.path.join(DATA, 'rg_contacts_backup.csv')
KNOWN_SRC = os.path.join(DATA, 'rg_contacts_deliver_60000.csv')
CUR = os.path.abspath(os.path.join(BASE, '..', 'xxx_9946_xxfilter_20261202.csv'))
OUT_DIR = os.path.abspath(os.path.join(BASE, '..'))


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
    ap.add_argument('--target', type=int, default=10000)
    ap.add_argument('--current', default=CUR)
    ap.add_argument('--pool', default=POOL)
    ap.add_argument('--out-dir', default=OUT_DIR)
    args = ap.parse_args()

    cur = list(csv.DictReader(open(args.current, encoding='utf-8-sig')))
    pool = list(csv.DictReader(open(args.pool, encoding='utf-8-sig')))
    head = list(cur[0].keys())
    need = args.target - len(cur)
    print(f'xx {len(cur)} x, xx {args.target}, xx {need} x')

    sup = build_suppression()
    known = load_known_sources(KNOWN_SRC)

#
    seen_p = {phone8(r.get('phone', '')) for r in cur}
    seen_n = {company_key(r.get('companyxx', '')) for r in cur
              if len(company_key(r.get('companyxx', ''))) >= 3}

#
    cand = [r for r in pool if phone8(r.get('phone', '')) not in seen_p]
    cand.sort(key=lambda r: (r.get('datasource', '').strip() not in known))

    added = []
    for r in cand:
        if len(added) >= need:
            break
        if classify(r, seen_p, seen_n, sup):
            continue
        added.append(r)
        seen_p.add(phone8(r.get('phone', '')))
        k = company_key(r.get('companyxx', ''))
        if k and len(k) >= 3:
            seen_n.add(k)
    print(f'xx {len(added)} x: {dict(Counter((r.get("datasource") or "").strip() for r in added))}')

    final = cur + added

#
    print('\n===== xxxxxxx =====')
    sup2 = build_suppression()
    chk_p, chk_n = set(), set()
    bad = Counter()
    for r in final:
        hit = classify(r, chk_p, chk_n, sup2)
        if hit:
            bad[hit[0]] += 1
            continue
        chk_p.add(phone8(r.get('phone', '')))
        k = company_key(r.get('companyxx', ''))
        if k and len(k) >= 3:
            chk_n.add(k)
    print(f'xxxx {len(final)} | xx {sum(bad.values())} {dict(bad)}')

    phones = [phone8(r.get('phone', '')) for r in final]
    print(f'xxphone {len(set(phones))}/{len(phones)} | xx {sum(1 for p in phones if not p)}')
#
    delivered = set()
    for line in open(os.path.join(DATA, 'delivered_history.txt'), encoding='utf-8'):
        d = phone8(line)
        if d:
            delivered.add(d)
    print(f'xxxx6xxx {sum(1 for p in phones if p in delivered)}')

    src = Counter((r.get('datasource') or '').strip() for r in final)
    n_new = sum(v for k, v in src.items() if k not in known)
    print(f'sourcexx: xsource {n_new} / xsource {len(final)-n_new}')
    for k, v in src.most_common():
        print(f'  {"xsource" if k not in known else "xsource"} {v:6}  {k}')

    if bad or len(set(phones)) != len(phones) or len(final) != args.target:
        print('\n[xxxx] xxx')
        sys.exit(2)

#
    base = f'xxx_{len(final)}_xx_20261202'
    csv_path = os.path.join(args.out_dir, base + '.csv')
    xlsx_path = os.path.join(args.out_dir, base + '.xlsx')
    tmp = csv_path + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=head)
        w.writeheader()
        w.writerows(final)
    os.replace(tmp, csv_path)
    write_xlsx(xlsx_path, head, final)
    print(f'\nxx -> {csv_path}')
    print(f'xx -> {xlsx_path}')


if __name__ == '__main__':
    main()
