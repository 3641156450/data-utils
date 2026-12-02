# -*- coding: utf-8 -*-
"""xxxxxxxxx：xxxxxx，xxxxxxx。"""
import csv
import os

from _v6_remove_list import hit_reason, norm

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = os.path.join(BASE, '20261202_10000.csv')


def main():
    with open(CSV, 'r', encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    hit = []
    for i, r in enumerate(rows, 1):
        nm = r.get('companyxx', '')
        h = hit_reason(nm)
        if h:
            hit.append((i, nm, r.get('xx', ''), h[0], h[1], r.get('datasource', '')))
    print('xxx %d x' % len(hit))
    out = os.path.join(BASE, '_v6_hit_preview.csv')
    with open(out, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['xx', 'companyxx', 'xx', 'xx', 'xxx', 'xsource'])
        w.writerows(hit)
    for x in hit:
        print('%d|%s|%s|%s|%s' % (x[0], x[2], norm(x[1]), x[3], x[4]))
    print('xxxx', out)


if __name__ == '__main__':
    main()
