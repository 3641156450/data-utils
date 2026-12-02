# -*- coding: utf-8 -*-
r"""终局闸门：一条命令跑完六轮全部判定尺子 + 1119 个历史被剔名 + 敏感口径 + 硬规则。

不再分轮。任何新批次进来，只需：
    python -X utf8 final_gate.py --input <csv路径>

退出码：0=全绿；2=有残留（看 _final_sweep_hits.csv）；3=规则自检失败。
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
                v = r.get('公司名称') or r.get('公司名稱') or ''
                if v:
                    names.add(norm(v))
    return names


def check_rows(rows, removed, sup):
    cp, cn, bad, hits = set(), set(), Counter(), []
    for i, r in enumerate(rows, 1):
        nm = r.get('公司名稱', '')
        n = norm(nm)
        why = None
        if bad_reason(nm):
            why = '第二轮残留'
        elif v3_residual(nm):
            why = '第三轮残留'
        elif is_added_bad(nm):
            why = '补入复核残留'
        elif v4_hit(nm):
            why = '第四轮残留'
        elif v5_hit(nm):
            why = '第五轮残留'
        elif v6_hit(nm):
            why = '第六轮残留'
        elif n in removed:
            why = '历史被剔名回流'
        elif n not in KEEP_SET and brand_hit(nm):
            why = '品牌连锁漏网'
        elif sensitive_hit(nm, r.get('類別', '')):
            why = '敏感口径'
        elif '\\u' in nm:
            why = 'unicode残留'
        else:
            h = classify(r, cp, cn, sup)
            if h:
                why = '硬规则:' + h[0]
        if why:
            bad[why] += 1
            hits.append((i, n, r.get('電話', ''), why, r.get('來源鏈接', '')))
        else:
            cp.add(phone8(r.get('電話', '')))
            k = company_key(nm)
            if k and len(k) >= 3:
                cn.add(k)
    return bad, hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', default=os.path.join(OUT, '20261202_10000.csv'),
                    help='待筛 CSV 路径，默认当前正式交付件')
    ap.add_argument('--out', default=os.path.join(OUT, '_final_sweep_hits.csv'),
                    help='残留明细输出路径')
    args = ap.parse_args()

    ok, issues = boss_rules.audit()
    if not ok:
        print('[规则自检失败]', issues)
        sys.exit(3)

    with open(args.input, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    removed = all_removed_names()
    sup = build_suppression()
    print('输入 %s | %d 条' % (os.path.basename(args.input), len(rows)))
    print('一次过筛：六轮尺子 + %d 个历史被剔名 + 敏感口径 + 硬规则' % len(removed))

    bad, hits = check_rows(rows, removed, sup)
    with open(args.out, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['行号', '公司名', '電話', '残留原因', '來源鏈接'])
        w.writerows(hits)

    if hits:
        print('[未过] 残留 %d 条 %s' % (len(hits), dict(bad)))
        for x in hits[:50]:
            print('%d|%s|%s|%s' % (x[0], x[1], x[2], x[3]))
        print('明细 ->', args.out)
        sys.exit(2)
    print('[全绿] 残留 0 —— 该批次已一次过完全部已知规则')
    print('明细 ->', args.out)


if __name__ == '__main__':
    main()
