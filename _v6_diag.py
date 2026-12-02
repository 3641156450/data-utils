# -*- coding: utf-8 -*-
"""第六轮剔除清单诊断：列出全部命中，供人工核对误伤。"""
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
        nm = r.get('公司名稱', '')
        h = hit_reason(nm)
        if h:
            hit.append((i, nm, r.get('類別', ''), h[0], h[1], r.get('數據源', '')))
    print('总命中 %d 条' % len(hit))
    out = os.path.join(BASE, '_v6_hit_preview.csv')
    with open(out, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['行号', '公司名称', '类别', '原因', '命中词', '来源'])
        w.writerows(hit)
    for x in hit:
        print('%d|%s|%s|%s|%s' % (x[0], x[2], norm(x[1]), x[3], x[4]))
    print('预览写入', out)


if __name__ == '__main__':
    main()
