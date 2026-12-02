# -*- coding: utf-8 -*-
"""导出第五轮补入的 216 条（当前交付件电话 - pre_human5 备份电话），供人工逐条复核。"""
import csv
import os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
BK = os.path.join(BASE, 'backup')


def phone8(p):
    d = ''.join(ch for ch in (p or '') if ch.isdigit())
    return d[-8:] if len(d) >= 8 else d


cur = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
old = list(csv.DictReader(open(os.path.join(BK, '20261202_10000_pre_human5.csv'), encoding='utf-8-sig')))
oldp = {phone8(r.get('電話', '')) for r in old}
added = [r for r in cur if phone8(r.get('電話', '')) not in oldp]
print('补入 %d 条' % len(added))
out = os.path.join(OUT, '_v5_added_review.txt')
with open(out, 'w', encoding='utf-8') as f:
    for i, r in enumerate(added, 1):
        f.write('%d|%s|%s|%s\n' % (
            i, r.get('類別', ''), r.get('公司名稱', ''), r.get('數據源', '')))
print('导出', out)
