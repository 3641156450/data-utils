# -*- coding: utf-8 -*-
r"""xxx「xxxxxxx」xxxx。

xxxxxxx：apply_human_review4.load_removed_names() x AUDITS xxxxx，
xx/x/xx + xxxx + xxxxxxxxxxxxxx，xx miss sixty、
china logistics group xxxxxxxxxx。

xxxxxxxx import xxxx all_removed_names()，xxxxx AUDITS。
"""
import csv
import os
from _human2_bad_names import norm

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))

AUDITS = (
    'sensitive_removed_20261202.csv',
    'human_review_removed_20261202.csv',
    'human_review2_removed_20261202.csv',
    'human_review3_removed_20261202.csv',
    'human_review3_added_fix_20261202.csv',
    'unicode_fix_removed_20261202.csv',
    'human_review4_removed_20261202.csv',
    'human_review5_removed_20261202.csv',
    'human_review6_removed_20261202.csv',
    'final_clear_removed_20261202.csv',
    'final_read_removed_20261202.csv',
    'final_read2_removed_20261202.csv',
    'pass3_removed_20261202.csv',
    'pass2_removed_20261202.csv',
    'pass4_removed_20261202.csv',
    'pass5_removed_20261202.csv',
    'pass6_removed_20261202.csv',
    'pass7_removed_20261202.csv',
)


def all_removed_names():
    s = set()
    for fn in AUDITS:
        p = os.path.join(OUT, fn)
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                nm = norm(r.get('companyxx') or r.get('companyxx') or '')
                if nm:
                    s.add(nm)
    s.add(norm('xxx (xx)'))
#
    s.add(norm('Miss Sixty'))
    s.add(norm('W Interiors Limited'))
    s.add(norm('china logistics group ltd'))
    return s


if __name__ == '__main__':
    s = all_removed_names()
    print('xxxxxxxx %d x' % len(s))
    for x in ('misssixty', 'chinalogisticsgroup', 'winteriorsltd'):
        print('  %s -> %s' % (x, x in s))
