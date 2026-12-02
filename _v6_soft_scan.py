# -*- coding: utf-8 -*-
r"""第六轮：商贸/设计服务段二次挖潜——按实业特征词分组打印，供人工读。"""
import csv
import os
import re
import sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))

from apply_human_review6_20261202 import PRO_BLOCK, NON_IND, SOFT_ALLOW
from _human2_bad_names import norm

PASSED = os.path.join(OUT, '_v6_pool_passed.csv')

# 明确实业特征（生产/批零/维修/运输/建筑），只作人工阅读的分组提示
REAL = re.compile(
    r'manufactur|factory|mfg|trading|import|export|wholesale|distribut|suppl|'
    r'food|beverage|bakery|butcher|grocery|fruit|meat|seafood|catering|'
    r'electronic|electrical|electric|computer|software|telecom|communication|'
    r'print|packag|label|paper|logistic|shipping|freight|courier|transport|'
    r'repair|garage|automotive|motor|car |vehicle|'
    r'construct|building|plumb|air.?con|engineering|machine|metal|plastic|'
    r'furniture|textile|garment|jewel|watch|optic|photo|studio|'
    r'製造|制造|工廠|工厂|贸易|貿易|批发|批發|零售|電子|电器|電器|维修|修理|'
    r'汽车|汽車|印刷|包装|包裝|物流|运输|運輸|建筑|建築|工程|五金|塑胶|塑膠|'
    r'家具|服装|服裝|珠宝|珠寶|钟表|鍾錶|眼镜|眼鏡|摄影|攝影|电脑|電腦|'
    r'食品|食材|冰冻|冷凍|肉|菜| fruit|冰室|茶餐厅|茶餐聽|餐厅|餐廳|酒家',
    re.I,
)


def main():
    rows = list(csv.DictReader(open(PASSED, encoding='utf-8-sig')))
    groups = {'A_已放行美业': [], 'B_实业特征待读': [], 'C_其他待读': []}
    for r in rows:
        n = norm(r['公司名'])
        if PRO_BLOCK.search(n) or NON_IND.search(n):
            continue
        if SOFT_ALLOW.search(n):
            groups['A_已放行美业'].append(r)
        elif REAL.search(n):
            groups['B_实业特征待读'].append(r)
        else:
            groups['C_其他待读'].append(r)
    for g, rs in groups.items():
        print('\n===== %s %d 条 =====' % (g, len(rs)))
        for r in rs[:250]:
            print('%s|%s|%s' % (r['类别'], r['公司名'], r['来源'].replace(' HK ', '').replace('开放POI', '')))


if __name__ == '__main__':
    main()
