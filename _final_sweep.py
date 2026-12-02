# -*- coding: utf-8 -*-
r"""终局过筛：六轮所有尺子 + 所有历史被剔名 合并扫描当前交付件。
一次性列出全部残留，不再分轮。"""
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
                v = r.get('公司名称') or r.get('公司名稱') or ''
                if v:
                    names.add(norm(v))
    return names


def main():
    ok, issues = boss_rules.audit()
    print('规则自检', '全绿' if ok else issues)
    rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
    print('当前交付件 %d 条' % len(rows))
    removed = load_all_removed()
    print('历史被剔名汇总 %d 个' % len(removed))
    sup = build_suppression()
    cp, cn, bad = set(), set(), Counter()
    hits = []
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
    print('终局残留 %d %s' % (len(hits), dict(bad)))
    for x in hits[:200]:
        print('%d|%s|%s|%s' % (x[0], x[1], x[2], x[3]))
    out = os.path.join(OUT, '_final_sweep_hits.csv')
    with open(out, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['行号', '公司名', '電話', '残留原因', '來源鏈接'])
        w.writerows(hits)
    print('->', out)


if __name__ == '__main__':
    main()
