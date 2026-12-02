# -*- coding: utf-8 -*-
r"""xxxx：xxxxxxxxxxxxxx + 1119 xxxxxx + xxxx + xxx。

xxxx。xxxxxxx，xx：
    python -X utf8 final_gate.py --input <csvxx>

xxx：0=xx；2=xxx（x _final_sweep_hits.csv）；3=xxxxxx。
"""
import argparse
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
from _final_read_diag import hit as brand_hit
from _final_read_keep import KEEP_SET
from apply_human_review3_20261202 import v3_residual
from _v3_added_bad import is_added_bad
from all_removed import all_removed_names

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
    'final_clear_removed_20261202.csv',
    'final_read_removed_20261202.csv',
    'final_read2_removed_20261202.csv',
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


def check_rows(rows, removed, sup):
    cp, cn, bad, hits = set(), set(), Counter(), []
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
        elif n not in KEEP_SET and brand_hit(nm):
            why = 'xxxxxx'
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
    return bad, hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', default=os.path.join(OUT, '20261202_10000.csv'),
                    help='xfilter CSV xx，xxxxxxxxx')
    ap.add_argument('--out', default=os.path.join(OUT, '_final_sweep_hits.csv'),
                    help='xxxxxxxx')
    args = ap.parse_args()

    ok, issues = boss_rules.audit()
    if not ok:
        print('[xxxxxx]', issues)
        sys.exit(3)

    with open(args.input, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    removed = all_removed_names()
    sup = build_suppression()
    print('xx %s | %d x' % (os.path.basename(args.input), len(rows)))
    print('xxxfilter：xxxx + %d xxxxxx + xxxx + xxx' % len(removed))

    bad, hits = check_rows(rows, removed, sup)
    with open(args.out, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['xx', 'companyx', 'phone', 'xxxx', 'xsourcexx'])
        w.writerows(hits)

    if hits:
        print('[xx] xx %d x %s' % (len(hits), dict(bad)))
        for x in hits[:50]:
            print('%d|%s|%s|%s' % (x[0], x[1], x[2], x[3]))
        print('xx ->', args.out)
        sys.exit(2)
    print('[xx] xx 0 —— xxxxxxxxxxxxxx')
    print('xx ->', args.out)


if __name__ == '__main__':
    main()
