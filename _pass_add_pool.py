# -*- coding: utf-8 -*-
"""第三轮补量候选：从候选池筛明确实业，排除当前/历史/大牌，供人工挑白名单。"""
import csv, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
from _human2_bad_names import norm
from all_removed import all_removed_names

cur = {norm(r.get('公司名稱', '')) for r in csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig'))}
removed = all_removed_names()
# 已用过的两轮白名单
used = set()
for fn in ('_final_read_add_whitelist.py', '_final_read_add_whitelist2.py'):
    p = os.path.join(BASE, fn)
    if not os.path.exists(p):
        continue
    ns = {}
    exec(open(p, encoding='utf-8').read(), ns)
    for arr in ('ADD_NAMES',):
        for x in ns.get(arr, []):
            used.add(norm(x))

GOOD = {'制造', '制造维修', '贸易', '电子机电', '建筑工程', '服装纺织',
        '珠宝首饰', '物流运输', '印刷包装', '餐饮食品'}
import re
BRAND = re.compile(r'louis|vuitton|hermes|chanel|gucci|prada|dior|versace|cartier|rolex|'
                   r'omega|longines|breitling|jaeger|vacheron|panerai|ysl|la mer|'
                   r'kiehl|esteelauder|shiseido|lancome|sulwhasoo|雪花秀|q(e)?e?|samsung|'
                   r'sony|panasonic|toshiba|hitachi|siemens|philips|bosch|nike|adidas|'
                   r'uniqlo|muji|gap\b|mcm\b|mlb\b|coach|dyson|starbucks|mcdonald|'
                   r'kfc|subway|h\W*m|稻香|太兴|太興|翠华|喜茶|海底捞', re.I)

rows = list(csv.DictReader(open(os.path.join(OUT, '_final_read_pool2.csv'), encoding='utf-8-sig')))
seen = set()
out = []
for r in rows:
    nm = r.get('公司名稱', '').strip()
    n = norm(nm)
    cat = (r.get('類別') or '').strip()
    if cat not in GOOD or n in cur or n in removed or n in used or n in seen:
        continue
    if len(n) < 4 or BRAND.search(n):
        continue
    seen.add(n)
    out.append(r)
    if len(out) >= 80:
        break
with open(os.path.join(OUT, '_pass_add_pool.txt'), 'w', encoding='utf-8') as f:
    f.write('序|类别|公司名|电话\n')
    for i, r in enumerate(out, 1):
        f.write('%d|%s|%s|%s\n' % (i, (r.get('類別') or '').strip(), r.get('公司名稱', '').strip(), r.get('電話', '').strip()))
print('候选 %d 条 -> _pass_add_pool.txt' % len(out))
