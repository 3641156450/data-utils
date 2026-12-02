# -*- coding: utf-8 -*-
"""合并 A/B 两套独立命中，按公司名去重，输出供人工判定。"""
import csv, os
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
seen = {}
for tag in ('A', 'B'):
    p = os.path.join(OUT, '_pass%s_hits.csv' % tag)
    for r in csv.DictReader(open(p, encoding='utf-8-sig')):
        nm = r['公司名'].strip()
        key = nm
        if key not in seen:
            seen[key] = [nm, r['类别'], r['命中原因'], tag]
        else:
            seen[key][2] += ';' + r['命中原因']
            seen[key][3] += tag
rows = sorted(seen.values(), key=lambda x: x[0].lower())
with open(os.path.join(OUT, '_pass_merged.txt'), 'w', encoding='utf-8') as f:
    f.write('序号|类别|公司名|命中原因(套)\n')
    for i, (nm, cat, why, tag) in enumerate(rows, 1):
        f.write('%d|%s|%s|%s[%s]\n' % (i, cat, nm, why, tag))
print('合并去重 %d 条 -> _pass_merged.txt' % len(rows))
