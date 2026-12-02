# -*- coding: utf-8 -*-
"""xsourcexxxx(xxxxxxx, infinitebookings 2026): xx"xxx"xxxxxx。

xx: xxxdatasource(supplier/xxxx/xxxx)xnumberxxx, xxxxxx。
      xxxxxxxxsourcexxxxxx -> xxxxxxx, xxxxxxxxxxxx。
      xx: supervisorx"58820 xxxx 2416"x, xxxxxxx——xxxxxsupplierxx,
            xxxxxsourcexxxxxxxxxxx。

xx:
  python -X utf8 cross_source_overlap.py \
      --source xxxx=data/rg_contacts_deliver_60000.csv \
      --source xxxx=xxx.csv \
      --source xxx=data/rg_contacts_backup.csv \
      --out data/overlap_report_20261201.csv
  # phonexxxxxx phone/phone/Phone/tel/Mobile; xx --col xx
"""
import argparse
import collections
import csv
import itertools
import os
import re
import sys

COLS = ('phone', 'phone', 'Phone', 'phone', 'tel', 'Tel', 'Mobile', 'mobile', 'number', 'number')


def phone8(s):
    d = re.sub(r'\D', '', str(s or ''))
    return d[-8:] if len(d) >= 8 else ''


def load(path, col=None):
    with open(path, encoding='utf-8-sig', errors='ignore') as f:
        rd = csv.DictReader(f)
        use = col
        if not use:
            for c in COLS:
                if c in (rd.fieldnames or []):
                    use = c
                    break
        if not use:
            raise ValueError(f'{path}: xxxphonex, x --col xx')
        nums = set()
        rows = 0
        for r in rd:
            rows += 1
            p = phone8(r.get(use, ''))
            if p:
                nums.add(p)
    return nums, rows


def main():
    ap = argparse.ArgumentParser(description='xsourcenumberxxxx(xxxxx)')
    ap.add_argument('--source', action='append', required=True,
                    help='xx=CSVxx, xxx; x: xxxx=data/xxx.csv')
    ap.add_argument('--col', default=None, help='phonexx, xxxxxx')
    ap.add_argument('--out', default='data/overlap_report.csv', help='xxxxxx CSV')
    args = ap.parse_args()

    srcs = {}
    for s in args.source:
        if '=' not in s:
            raise ValueError(f'--source xxxx xx=xx, xx: {s}')
        label, path = s.split('=', 1)
        if not os.path.exists(path):
            print(f'[xx] {label}: xxxxx {path}')
            continue
        nums, rows = load(path, args.col)
        srcs[label] = nums
        print(f'{label:16} xx {rows:>7,} | xxx {len(nums):>7,}')

    if len(srcs) < 2:
        print('xxxxxxsourcexxxx')
        return 2

    print('\n===== xxxxxx =====')
    print(f'{"sourceA":16} {"sourceB":16} {"Axx":>9} {"Bxx":>9} {"xx":>9} {"xx/A":>8}')
    details = []
    names = list(srcs)
    for a, b in itertools.combinations(names, 2):
        sa, sb = srcs[a], srcs[b]
        both = sa & sb
        print(f'{a:16} {b:16} {len(sa-sb):>9,} {len(sb-sa):>9,} {len(both):>9,} {len(both)/max(1,len(sa)):>7.1%}')
        for p in sorted(both)[:500]:
            details.append({'sourceA': a, 'sourceB': b, 'xxnumber': p})

    union = set().union(*srcs.values())
    print(f'\nxsourcexx: {len(union):,} xxxx')
    for n, s in srcs.items():
        print(f'  {n:16} xx {len(s - union | (s - set().union(*(v for k,v in srcs.items() if k!=n)))):,} x')

    os.makedirs(os.path.dirname(args.out) or '.', exist_ok=True)
    tmp = args.out + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['sourceA', 'sourceB', 'xxnumber'])
        w.writeheader()
        w.writerows(details)
    os.replace(tmp, args.out)
    print(f'\nxxxxxx(xxxx500) -> {args.out} ({len(details)} x)')
    print('\nxx: xxxx = xxxxxx。xxxxxxxx, xxxxxxx;')
    print('      xxxxxxxx, xxxxxxxxxxxxx, xxxxsupplierxx。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
