# -*- coding: utf-8 -*-
r"""统一的「全部历史被剔名」防回流表。

修复机制性漏洞：apply_human_review4.load_removed_names() 的 AUDITS 只到第三轮，
第四/五/六轮 + 终局清零 + 最后一次复核的留档都没并进来，导致 miss sixty、
china logistics group 这类历史剔名反复回流。

所有补量脚本一律 import 本模块的 all_removed_names()，不再各自拼 AUDITS。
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
                nm = norm(r.get('公司名称') or r.get('公司名稱') or '')
                if nm:
                    s.add(nm)
    s.add(norm('养和堂 (观塘)'))
    # 硬编码在脚本里但从未进留档的老剔名
    s.add(norm('Miss Sixty'))
    s.add(norm('W Interiors Limited'))
    s.add(norm('china logistics group ltd'))
    return s


if __name__ == '__main__':
    s = all_removed_names()
    print('统一防回流被剔名 %d 条' % len(s))
    for x in ('misssixty', 'chinalogisticsgroup', 'winteriorsltd'):
        print('  %s -> %s' % (x, x in s))
