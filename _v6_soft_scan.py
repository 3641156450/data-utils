# -*- coding: utf-8 -*-
r"""xxx：xx/xxxxxxxxx——xxxxxxxxxx，xxxx。"""
import csv
import os
import re
import sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))

from apply_human_review6_20261202 import PRO_BLOCK, NON_IND, SOFT_ALLOW
from _human2_bad_names import norm

PASSED = os.path.join(OUT, '_v6_pool_passed.csv')

#
REAL = re.compile(
    r'manufactur|factory|mfg|trading|import|export|wholesale|distribut|suppl|'
    r'food|beverage|bakery|butcher|grocery|fruit|meat|seafood|catering|'
    r'electronic|electrical|electric|computer|software|telecom|communication|'
    r'print|packag|label|paper|logistic|shipping|freight|courier|transport|'
    r'repair|garage|automotive|motor|car |vehicle|'
    r'construct|building|plumb|air.?con|engineering|machine|metal|plastic|'
    r'furniture|textile|garment|jewel|watch|optic|photo|studio|'
    r'mfg|mfg|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|'
    r'xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|'
    r'xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|'
    r'xx|xx|xx|xx|x|x| fruit|xx|xxx|xxx|xx|xx|xx',
    re.I,
)


def main():
    rows = list(csv.DictReader(open(PASSED, encoding='utf-8-sig')))
    groups = {'A_xxxxx': [], 'B_xxxxxx': [], 'C_xxxx': []}
    for r in rows:
        n = norm(r['companyx'])
        if PRO_BLOCK.search(n) or NON_IND.search(n):
            continue
        if SOFT_ALLOW.search(n):
            groups['A_xxxxx'].append(r)
        elif REAL.search(n):
            groups['B_xxxxxx'].append(r)
        else:
            groups['C_xxxx'].append(r)
    for g, rs in groups.items():
        print('\n===== %s %d x =====' % (g, len(rs)))
        for r in rs[:250]:
            print('%s|%s|%s' % (r['xx'], r['companyx'], r['xsource'].replace(' RG ', '').replace('xxPOI', '')))


if __name__ == '__main__':
    main()
