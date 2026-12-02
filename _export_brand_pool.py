# -*- coding: utf-8 -*-
"""导出两个高风险源(商场/Overture)里品牌高发类别的全量清单，供人工逐条读。"""
import csv, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
HI_SRC = {'Overture Maps 开放POI', 'HK 商场店铺目录'}
HI_CAT = {'服装纺织', '美容美发', '珠宝首饰', '商贸服务', '专业服务', '设计服务'}
n = 0
with open(os.path.join(OUT, '_brand_pool.txt'), 'w', encoding='utf-8') as f:
    f.write('行号|类别|公司名\n')
    for i, r in enumerate(rows, 1):
        if r.get('數據源', '') in HI_SRC and r.get('類別', '').strip() in HI_CAT:
            f.write('%d|%s|%s\n' % (i, r.get('類別', ''), dec(r.get('公司名稱', ''))))
            n += 1
print('导出 %d 条 -> _brand_pool.txt' % n)
