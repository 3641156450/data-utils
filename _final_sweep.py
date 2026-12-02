# -*- coding: utf-8 -*-
r"""xxxfilter：xxxxxx + xxxxxxx xxxxxxxxx。
xxxxxxxxx，xxxx。"""
import csv
import os
import sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))

import boss_rules
from rescreen_delivery_20261202 import read_xlsx, classify, company_key
from suppression_filter import build_suppression, phone8
from sensitive_filter import sensitive_hit
from _human2_bad_names import bad_reason, norm
from _v4_remove_list import hit_reason as v4_hit
from _v5_remove_list import hit_reason as v5_hit
from _v6_remove_list import hit_reason as v6_hit
from apply_human_review3_20261202 import v3_residual
from _v3_added_bad import is_added_bad

AUDITS = [
    'sensitive_removed_20261202.csv',
    'human_review_removed_20261202.csv',
    'human_review2_removed_20261202.csv',
    'human_review3_removed_20261202.csv',
    'human_review3_added_fix_20261202.csv',
    'unicode_fix_removed_20261202.csv',
    'human_review4_removed_20261202.csv',
    'human_review5_removed_20261202.csv',
    'human_review6_removed_20261202.csv',
]


def load_all_removed():
    names = set()
    for fn in AUDITS:
        p = os.path.join(OUT, fn)
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                v = r.get('companyxx') or r.get('companyxx') or ''
                if v:
                    names.add(norm(v))
    return names


def main():
    ok, issues = boss_rules.audit()
    print('xxxx', 'xx' if ok else issues)
    rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
    print('xxxxx %d x' % len(rows))
    removed = load_all_removed()
    print('xxxxxxx %d x' % len(removed))
    sup = build_suppression()
    cp, cn, bad = set(), set(), Counter()
    hits = []
    for i, r in enumerate(rows, 1):
        nm = r.get('companyxx', '')
        n = norm(nm)
        why = None
        if bad_reason(nm):
            why = 'xxxxx'
        elif v3_residual(nm):
            why = 'xxxxx'
        elif is_added_bad(nm):
            why = 'xxxxxx'
        elif v4_hit(nm):
            why = 'xxxxx'
        elif v5_hit(nm):
            why = 'xxxxx'
        elif v6_hit(nm):
            why = 'xxxxx'
        elif n in removed:
            why = 'xxxxxxx'
        elif sensitive_hit(nm, r.get('xx', '')):
            why = 'xxxx'
        elif '\\u' in nm:
            why = 'unicodexx'
        else:
            h = classify(r, cp, cn, sup)
            if h:
                why = 'xxx:' + h[0]
        if why:
            bad[why] += 1
            hits.append((i, n, r.get('phone', ''), why, r.get('xsourcexx', '')))
        else:
            cp.add(phone8(r.get('phone', '')))
            k = company_key(nm)
            if k and len(k) >= 3:
                cn.add(k)
    print('xxxx %d %s' % (len(hits), dict(bad)))
    for x in hits[:200]:
        print('%d|%s|%s|%s' % (x[0], x[1], x[2], x[3]))
    out = os.path.join(OUT, '_final_sweep_hits.csv')
    with open(out, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['xx', 'companyx', 'phone', 'xxxx', 'xsourcexx'])
        w.writerows(hits)
    print('->', out)


if __name__ == '__main__':
    main()
