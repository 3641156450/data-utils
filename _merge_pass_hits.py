# -*- coding: utf-8 -*-
"""xx A/B xxxxxx，xcompanyxxx，xxxxxxx。"""
import csv, os
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
seen = {}
for tag in ('A', 'B'):
    p = os.path.join(OUT, '_pass%s_hits.csv' % tag)
    for r in csv.DictReader(open(p, encoding='utf-8-sig')):
        nm = r['companyx'].strip()
        key = nm
        if key not in seen:
            seen[key] = [nm, r['xx'], r['xxxx'], tag]
        else:
            seen[key][2] += ';' + r['xxxx']
            seen[key][3] += tag
rows = sorted(seen.values(), key=lambda x: x[0].lower())
with open(os.path.join(OUT, '_pass_merged.txt'), 'w', encoding='utf-8') as f:
    f.write('xx|xx|companyx|xxxx(x)\n')
    for i, (nm, cat, why, tag) in enumerate(rows, 1):
        f.write('%d|%s|%s|%s[%s]\n' % (i, cat, nm, why, tag))
print('xxxx %d x -> _pass_merged.txt' % len(rows))
