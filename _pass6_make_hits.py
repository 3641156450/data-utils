# -*- coding: utf-8 -*-
import csv, os
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
from _pass6_brand_names import PASS6_BRANDS
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
hits = []
for i, r in enumerate(rows, 1):
    nm = r.get('公司名稱', '').strip()
    if nm in PASS6_BRANDS:
        hits.append([i, nm, r.get('類別', ''), '中型品牌/本地连锁', r.get('來源鏈接', '')])
with open(os.path.join(OUT, '_pass6_hits.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f); w.writerow(['行号','公司名','类别','命中原因','来源链接']); w.writerows(hits)
print('命中', len(hits))
for h in hits:
    print('%d|%s|%s' % (h[0], h[1], h[2]))
