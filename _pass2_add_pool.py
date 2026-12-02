# -*- coding: utf-8 -*-
"""第二遍补量候选：干净实业，排除当前/历史/品牌，供人工挑 129 条白名单。"""
import csv, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
from _human2_bad_names import norm
from all_removed import all_removed_names
from apply_final_read_20261202 import brand_hit, PRO_BLOCK, NON_IND

cur = {norm(r.get('公司名稱', '')) for r in csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig'))}
removed = all_removed_names()
used = set()
for fn in ('_final_read_add_whitelist.py', '_final_read_add_whitelist2.py', '_pass3_add_whitelist.py'):
    p = os.path.join(BASE, fn)
    if not os.path.exists(p):
        continue
    ns = {}
    exec(open(p, encoding='utf-8').read(), ns)
    for x in ns.get('ADD_NAMES', []):
        used.add(norm(x))

GOOD = {'制造', '制造维修', '贸易', '电子机电', '建筑工程', '服装纺织',
        '珠宝首饰', '物流运输', '印刷包装', '餐饮食品'}
rows = list(csv.DictReader(open(os.path.join(OUT, '_final_read_pool2.csv'), encoding='utf-8-sig')))
seen, out = set(), []
for r in rows:
    nm = r.get('公司名稱', '').strip()
    n = norm(nm)
    cat = (r.get('類別') or '').strip()
    if cat not in GOOD or n in cur or n in removed or n in used or n in seen:
        continue
    if len(n) < 4 or PRO_BLOCK.search(n) or NON_IND.search(n) or brand_hit(nm):
        continue
    seen.add(n)
    out.append(r)
with open(os.path.join(OUT, '_pass2_add_pool.txt'), 'w', encoding='utf-8') as f:
    f.write('序|类别|公司名|电话\n')
    for i, r in enumerate(out, 1):
        f.write('%d|%s|%s|%s\n' % (i, (r.get('類別') or '').strip(), r.get('公司名稱', '').strip(), r.get('電話', '').strip()))
print('候选 %d 条 -> _pass2_add_pool.txt' % len(out))
