# -*- coding: utf-8 -*-
r"""补量池二次诊断：扩展源集含 Overture + 品牌尺子防回流，找全部可补实业。"""
import csv
import os
import sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))
DATA = os.path.join(BASE, 'data')

from _human2_bad_names import norm
from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history
from apply_human_review4_20261202 import load_removed_names
from apply_final_read_20261202 import (
    all_hit, soft_cat_ok, PRO_BLOCK, NON_IND, BLOCK_NAME, load_final_mines,
)
from _final_read_diag import hit as brand_hit
from rescreen_delivery_20261202 import company_key
from suppression_filter import build_suppression, phone8

# 扩展源：CLEAN_SRC + Overture（当前交付件已用 4623 条，非新源，继续同一来源补）
EXT_SRC = set(CLEAN_SRC) | {'Overture Maps 开放POI'}
EXT_CAT = {'制造', '制造维修', '贸易', '电子机电', '建筑工程',
           '服装纺织', '珠宝首饰', '物流运输', '印刷包装', '餐饮食品',
           '商貿服务', '商贸服务', '专业服务', '美容美发', '设计服务'}
GOOD_CAT = {'制造', '制造维修', '贸易', '电子机电', '建筑工程',
            '服装纺织', '珠宝首饰', '物流运输', '印刷包装', '餐饮食品'}

POOLS = [
    os.path.join(DATA, 'hk_contacts_backup.csv'),
    os.path.join(OUT, '交付候选_10000_20261202.csv'),
    os.path.join(OUT, '交付候选_newsource_20261202.csv'),
]
CUR = os.path.join(OUT, '20261202_10000.csv')
DST = os.path.join(OUT, '_final_read_pool2.csv')


def main():
    cur = list(csv.DictReader(open(CUR, encoding='utf-8-sig')))
    seen_p = {phone8(r.get('電話', '')) for r in cur}
    seen_n = {company_key(r.get('公司名稱', '')) for r in cur
              if len(company_key(r.get('公司名稱', ''))) >= 3}
    hist = load_history()
    removed_names = load_removed_names() | set(load_final_mines().keys())
    sup = build_suppression()

    kept_seen_p, kept_seen_n = set(seen_p), set(seen_n)
    result, seen_pool = [], Counter()
    for pool_path in POOLS:
        if not os.path.exists(pool_path):
            continue
        for r in csv.DictReader(open(pool_path, encoding='utf-8-sig')):
            n = norm(r.get('公司名稱', ''))
            p8 = phone8(r.get('電話', ''))
            if not n or not p8:
                continue
            if p8 in kept_seen_p or p8 in hist or p8 in sup:
                continue
            k = company_key(r.get('公司名稱', ''))
            if k and len(k) >= 3 and k in kept_seen_n:
                continue
            if (r.get('數據源') or '').strip() not in EXT_SRC:
                continue
            cat = (r.get('類別') or '').strip()
            if cat not in EXT_CAT:
                continue
            if BAD_NAME.search(n) or PRO_BLOCK.search(n) or NON_IND.search(n):
                continue
            if n in BLOCK_NAME or n in removed_names:
                continue
            if all_hit(r.get('公司名稱', '')):
                continue
            if brand_hit(r.get('公司名稱', '')):
                continue
            if not soft_cat_ok(r):
                continue
            if n in seen_pool:
                continue
            seen_pool[n] += 1
            r = dict(r)
            r['_prio'] = 0 if n in __import__('_v6_add_whitelist', fromlist=['V6_REAL_ADD']).V6_REAL_ADD else (1 if cat in GOOD_CAT else 2)
            result.append(r)
            kept_seen_p.add(p8)
            if k and len(k) >= 3:
                kept_seen_n.add(k)

    result.sort(key=lambda r: r['_prio'])
    with open(DST, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['公司名稱','電話','號碼類型','郵箱','數據源','來源鏈接','類別'], extrasaction='ignore')
        w.writeheader()
        w.writerows(result)
    print('可补候选合计 %d 条' % len(result))
    print('源分布:', dict(Counter((r.get('數據源') or '').strip() for r in result)))
    print('类别分布:', dict(Counter((r.get('類別') or '').strip() for r in result).most_common()))
    print('写出 ->', DST)
    for r in result:
        print('  %s | %s | %s | %s' % (r['_prio'], (r.get('類別') or '').strip(), norm(r.get('公司名稱','')), (r.get('電話') or '').strip()))


if __name__ == '__main__':
    main()
