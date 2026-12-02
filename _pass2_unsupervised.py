# -*- coding: utf-8 -*-
r"""xxxxxxx：xxxxxxx，xxxxxxxxx。
x 10000 xx「xxxx + xsource + xx」xx，xxxxxxxx/xxxxxxxxxx。
xxxxxxxxdataxx，xxxxx A/B xxxxxxx。
"""
import csv, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')

#
pure_en = re.compile(r'^[A-Za-z][A-Za-z0-9 .,&\'/-]*$')
groups = {'en_name': [], 'mall_shop': [], 'short_cn': []}
for i, r in enumerate(rows, 1):
    nm = dec(r.get('companyxx', '')).strip()
    src = r.get('datasource', '')
    cat = r.get('xx', '').strip()
    rec = '%d|%s|%s|%s' % (i, cat, nm, src.replace(' RG', '').replace(' Maps xx', ''))
    if pure_en.match(nm):
        groups['en_name'].append((nm, rec))
    if src in ('RG xxxxxx', 'SiteC Maps xxPOI') and cat in ('xxxx','xxxx','xxxx'):
        groups['mall_shop'].append((nm, rec))
    if re.search(r'[\u4e00-\u9fff]', nm) and len(re.sub(r'\s','',nm)) <= 4:
        groups['short_cn'].append((nm, rec))

for g, items in groups.items():
    items.sort(key=lambda x: x[0].lower())
    p = os.path.join(OUT, '_pass2_%s.txt' % g)
    with open(p, 'w', encoding='utf-8') as f:
        f.write('xx|xx|companyx|xsource\n')
        for _, rec in items:
            f.write(rec + '\n')
    print('%s: %d x -> _pass2_%s.txt' % (g, len(items), g))
