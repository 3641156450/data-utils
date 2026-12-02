# -*- coding: utf-8 -*-
"""xxxxxxxsource(xx/SiteC)xxxxxxxxxxxx，xxxxxx。"""
import csv, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
HI_SRC = {'SiteC Maps xxPOI', 'RG xxxxxx'}
HI_CAT = {'xxxx', 'xxxx', 'xxxx', 'xxxx', 'xxxx', 'xxxx'}
n = 0
with open(os.path.join(OUT, '_brand_pool.txt'), 'w', encoding='utf-8') as f:
    f.write('xx|xx|companyx\n')
    for i, r in enumerate(rows, 1):
        if r.get('datasource', '') in HI_SRC and r.get('xx', '').strip() in HI_CAT:
            f.write('%d|%s|%s\n' % (i, r.get('xx', ''), dec(r.get('companyxx', ''))))
            n += 1
print('xx %d x -> _brand_pool.txt' % n)
