# -*- coding: utf-8 -*-
"""xxxxxxx：xxxxfilterxxxx，xxxx/xx/xx，xxxxxxx。"""
import csv, os, sys
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
from _human2_bad_names import norm
from all_removed import all_removed_names

cur = {norm(r.get('companyxx', '')) for r in csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig'))}
removed = all_removed_names()
#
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

GOOD = {'mfg', 'mfgxx', 'xx', 'xxxx', 'xxxx', 'xxxx',
        'xxxx', 'xxxx', 'xxxx', 'xxxx'}
import re
BRAND = re.compile(r'louis|vuitton|hermes|chanel|gucci|prada|dior|versace|cartier|rolex|'
                   r'omega|longines|breitling|jaeger|vacheron|panerai|ysl|la mer|'
                   r'kiehl|esteelauder|shiseido|lancome|sulwhasoo|xxx|q(e)?e?|samsung|'
                   r'sony|panasonic|toshiba|hitachi|siemens|philips|bosch|nike|adidas|'
                   r'uniqlo|muji|gap\b|mcm\b|mlb\b|coach|dyson|starbucks|mcdonald|'
                   r'kfc|subway|h\W*m|xx|xx|xx|xx|xx|xxx', re.I)

rows = list(csv.DictReader(open(os.path.join(OUT, '_final_read_pool2.csv'), encoding='utf-8-sig')))
seen = set()
out = []
for r in rows:
    nm = r.get('companyxx', '').strip()
    n = norm(nm)
    cat = (r.get('xx') or '').strip()
    if cat not in GOOD or n in cur or n in removed or n in used or n in seen:
        continue
    if len(n) < 4 or BRAND.search(n):
        continue
    seen.add(n)
    out.append(r)
    if len(out) >= 80:
        break
with open(os.path.join(OUT, '_pass_add_pool.txt'), 'w', encoding='utf-8') as f:
    f.write('x|xx|companyx|phone\n')
    for i, r in enumerate(out, 1):
        f.write('%d|%s|%s|%s\n' % (i, (r.get('xx') or '').strip(), r.get('companyxx', '').strip(), r.get('phone', '').strip()))
print('xx %d x -> _pass_add_pool.txt' % len(out))
