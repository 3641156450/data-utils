# -*- coding: utf-8 -*-
"""第二轮修订后独立验收：xlsx/csv一致、三把尺子、去重、撞历史、来源链接、Emoji/占位。"""
import csv, os, sys
from collections import Counter
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))
DATA = os.path.join(BASE, 'data')

from rescreen_delivery_20261202 import read_xlsx, classify, company_key
from suppression_filter import build_suppression, phone8
from sensitive_filter import sensitive_hit
from _human2_bad_names import bad_reason, norm
from _v4_remove_list import hit_reason
from _v5_remove_list import hit_reason as v5_hit
from _v6_remove_list import hit_reason as v6_hit
from apply_human_review3_20261202 import v3_residual
from _v3_added_bad import is_added_bad
from _final_read_diag import hit as brand_hit
from _final_read_keep import KEEP_SET
from all_removed import all_removed_names

removed_all = all_removed_names()

h, xr = read_xlsx(os.path.join(OUT, '20261202_10000.xlsx'))
cr = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
print('xlsx %d | csv %d | 表头一致 %s' % (len(xr), len(cr), h == list(cr[0].keys())))
same = all(all(str(a.get(k, '')) == str(b.get(k, '')) for k in h) for a, b in zip(xr, cr))
print('逐行一致', same)

hist = set()
for p in (os.path.join(DATA, 'delivered_history.txt'),
          os.path.join(DATA, 'hk_contacts_deliver_60000.csv')):
    if os.path.exists(p):
        for line in open(p, encoding='utf-8', errors='ignore'):
            d = phone8(line)
            if d:
                hist.add(d)

sup = build_suppression()
cp, cn, bad = set(), set(), Counter()
for r in cr:
    nm = r.get('公司名稱', '')
    res = bad_reason(nm)
    if res:
        bad['人工判定残留:' + res[0]] += 1
        continue
    if v3_residual(nm):
        bad['第三轮特征残留'] += 1
        continue
    if is_added_bad(nm):
        bad['补入复核残留'] += 1
        continue
    why4 = hit_reason(nm)
    if why4:
        bad['第四轮人工残留:' + why4[0]] += 1
        continue
    why5 = v5_hit(nm)
    if why5:
        bad['第五轮人工残留:' + why5[0]] += 1
        continue
    why6 = v6_hit(nm)
    if why6:
        bad['第六轮人工残留:' + why6[0]] += 1
        continue
    if norm(nm) in removed_all:
        bad['历史被剔名回流'] += 1
        continue
    if norm(nm) not in KEEP_SET and brand_hit(nm):
        bad['品牌连锁漏网:' + brand_hit(nm)] += 1
        continue
    why = sensitive_hit(nm, r.get('類別', ''))
    if why:
        bad['敏感:' + why] += 1
        continue
    hit = classify(r, cp, cn, sup)
    if hit:
        bad['硬规则:' + hit[0]] += 1
        continue
    cp.add(phone8(r.get('電話', '')))
    k = company_key(nm)
    if k and len(k) >= 3:
        cn.add(k)
print('违规', dict(bad))
ph = [phone8(r.get('電話', '')) for r in cr]
print('唯一号 %d/%d 空号 %d 撞已交付 %d' % (len(set(ph)), len(ph),
      sum(1 for p in ph if not p), sum(1 for p in ph if p in hist)))
print('来源链接空 %d | 公司名空 %d' % (
    sum(1 for r in cr if not (r.get('來源鏈接') or '').strip()),
    sum(1 for r in cr if not (r.get('公司名稱') or '').strip())))
print('unicode反斜杠名残留 %d' % sum(1 for r in cr if '\\u' in r.get('公司名稱', '')))
print('数据源分布', dict(Counter((r.get('數據源') or '').strip() for r in cr)))
