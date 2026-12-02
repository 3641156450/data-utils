# -*- coding: utf-8 -*-
"""跨源重叠测试(民间论坛实战法, infinitebookings 2026): 验证"净新率"到底谁的问题。

原理: 把每个数据源(供应商/自有渠道/客户总库)的号码打标签, 两两比对重叠。
      两个都号称独家的源若有大量重叠 -> 至少一方在转卖, 或客户自己多渠道重复采购。
      用途: 上司说"58820 撞完只剩 2416"时, 拿这份报告对账——重复不全是供应商的锅,
            客户自己多源采购同样会产生内部撞号。

用法:
  python -X utf8 cross_source_overlap.py \
      --source 我方交付=data/hk_contacts_deliver_60000.csv \
      --source 客户总库=客户库.csv \
      --source 备用池=data/hk_contacts_backup.csv \
      --out data/overlap_report_20261201.csv
  # 电话列名自动识别 電話/电话/Phone/tel/Mobile; 也可 --col 指定
"""
import argparse
import collections
import csv
import itertools
import os
import re
import sys

COLS = ('電話', '电话', 'Phone', 'phone', 'tel', 'Tel', 'Mobile', 'mobile', '号码', '號碼')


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
            raise ValueError(f'{path}: 找不到电话列, 用 --col 指定')
        nums = set()
        rows = 0
        for r in rd:
            rows += 1
            p = phone8(r.get(use, ''))
            if p:
                nums.add(p)
    return nums, rows


def main():
    ap = argparse.ArgumentParser(description='跨源号码重叠测试(民间实战法)')
    ap.add_argument('--source', action='append', required=True,
                    help='标签=CSV路径, 可多次; 例: 我方交付=data/xxx.csv')
    ap.add_argument('--col', default=None, help='电话列名, 默认自动识别')
    ap.add_argument('--out', default='data/overlap_report.csv', help='重叠样本明细 CSV')
    args = ap.parse_args()

    srcs = {}
    for s in args.source:
        if '=' not in s:
            raise ValueError(f'--source 格式应为 标签=路径, 收到: {s}')
        label, path = s.split('=', 1)
        if not os.path.exists(path):
            print(f'[跳过] {label}: 文件不存在 {path}')
            continue
        nums, rows = load(path, args.col)
        srcs[label] = nums
        print(f'{label:16} 行数 {rows:>7,} | 唯一号 {len(nums):>7,}')

    if len(srcs) < 2:
        print('至少两个有效源才能比对')
        return 2

    print('\n===== 两两重叠矩阵 =====')
    print(f'{"源A":16} {"源B":16} {"A独占":>9} {"B独占":>9} {"重叠":>9} {"重叠/A":>8}')
    details = []
    names = list(srcs)
    for a, b in itertools.combinations(names, 2):
        sa, sb = srcs[a], srcs[b]
        both = sa & sb
        print(f'{a:16} {b:16} {len(sa-sb):>9,} {len(sb-sa):>9,} {len(both):>9,} {len(both)/max(1,len(sa)):>7.1%}')
        for p in sorted(both)[:500]:
            details.append({'源A': a, '源B': b, '重叠号码': p})

    union = set().union(*srcs.values())
    print(f'\n全源并集: {len(union):,} 个唯一号')
    for n, s in srcs.items():
        print(f'  {n:16} 独占 {len(s - union | (s - set().union(*(v for k,v in srcs.items() if k!=n)))):,} 个')

    os.makedirs(os.path.dirname(args.out) or '.', exist_ok=True)
    tmp = args.out + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['源A', '源B', '重叠号码'])
        w.writeheader()
        w.writerows(details)
    os.replace(tmp, args.out)
    print(f'\n重叠样本明细(每对最多500) -> {args.out} ({len(details)} 行)')
    print('\n读法: 重叠率高 = 两边大量撞号。若两边都号称独家, 至少一方在转卖;')
    print('      若一边是客户总库, 说明客户自己多渠道重复采购, 不能全算供应商的锅。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
