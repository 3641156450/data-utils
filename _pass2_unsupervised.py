# -*- coding: utf-8 -*-
r"""第二遍独立验证：无监督异常分组，不预设任何品牌词表。
把 10000 条按「名字形态 + 来源 + 类别」分组，输出最可能藏品牌/连琐的组供人工逐条读。
分组维度完全来自数据本身，与第一遍的 A/B 词表无任何复用。
"""
import csv, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')

# 组1: 纯英文/字母数字名（无中文）——品牌最容易藏这里
pure_en = re.compile(r'^[A-Za-z][A-Za-z0-9 .,&\'/-]*$')
groups = {'en_name': [], 'mall_shop': [], 'short_cn': []}
for i, r in enumerate(rows, 1):
    nm = dec(r.get('公司名稱', '')).strip()
    src = r.get('數據源', '')
    cat = r.get('類別', '').strip()
    rec = '%d|%s|%s|%s' % (i, cat, nm, src.replace(' HK', '').replace(' Maps 开放', ''))
    if pure_en.match(nm):
        groups['en_name'].append((nm, rec))
    if src in ('HK 商场店铺目录', 'Overture Maps 开放POI') and cat in ('服装纺织','美容美发','珠宝首饰'):
        groups['mall_shop'].append((nm, rec))
    if re.search(r'[\u4e00-\u9fff]', nm) and len(re.sub(r'\s','',nm)) <= 4:
        groups['short_cn'].append((nm, rec))

for g, items in groups.items():
    items.sort(key=lambda x: x[0].lower())
    p = os.path.join(OUT, '_pass2_%s.txt' % g)
    with open(p, 'w', encoding='utf-8') as f:
        f.write('行号|类别|公司名|来源\n')
        for _, rec in items:
            f.write(rec + '\n')
    print('%s: %d 条 -> _pass2_%s.txt' % (g, len(items), g))
