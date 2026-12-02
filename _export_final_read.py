# -*- coding: utf-8 -*-
"""xxxxxx：xxxxxxxxxxxxxxxx（unicode xxx），xxxxx。"""
import csv, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')

def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')

p = os.path.join(OUT, '_readall_final.txt')
with open(p, 'w', encoding='utf-8') as f:
    f.write('xx|xx|companyx|xsource\n')
    for i, r in enumerate(rows, 1):
        f.write('%d|%s|%s|%s\n' % (
            i,
            r.get('xx', ''),
            dec(r.get('companyxx', '')),
            (r.get('datasource') or '').replace(' RG ', '').replace('xxPOI', '')))
print('xx %d x -> %s' % (len(rows), p))
