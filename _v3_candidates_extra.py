# -*- coding: utf-8 -*-
"""xxxxxxxxx：xxxxxxxxxxxxxxxxxxx。xxx，xxx。"""
import csv, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
SRC = r'<DELIVERABLES_DIR>\20261202_10000.csv'
OUT = r'<DELIVERABLES_DIR>\_v3_candidates_extra.txt'
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
PAT = [
    ('xx', 'xxxx'), ('xx', 'xxxx'), ('xx', 'xxxx'),
    ('xx', 'xx'), ('xx', 'xx'), ('Theatre', 'xx'), ('xx', 'xx'), ('Cinema', 'xx'),
    ('xx', 'xx'), ('xx', 'xx'), (' Park', 'xx/xx'),
    ('xx', 'xxxmedical'), ('xx', 'xxxmedical'),
    ('xxx', 'xx'), ('xx', 'xx'), ('Swimming', 'xx'),
    ('university', 'university'), ('University', 'university'), ('College', 'college'),
    ('school', 'school'), ('training', 'training'), ('education', 'education'), ('Education', 'education'),
    ('hospital', 'hospital'), ('Hospital', 'hospital'), ('healthdept', 'governmentxx'),
    ('government', 'government'), ('civilaffairs', 'government'), ('xaffairs', 'government'), ('xxx', 'government'),
    ('xxx', 'government'), ('xxx', 'government'), ('councillor', 'councillorx'), ('office', 'office'),
    ('insurance', 'insurance'), ('Insurance', 'insurance'),
    ('church', 'church'), ('temple', 'temple'), ('x', 'xx'),
    ('x', 'funeral'), ('xx', 'funeral'),
    ('x', 'funeral'), ('xx', 'funeral'),
]
rows = []
with open(SRC, 'r', encoding='utf-8-sig', newline='') as f:
    for i, r in enumerate(csv.DictReader(f), 1):
        name = dec(r.get('companyxx', ''))
        low = name.lower()
        hits = [why for kw, why in PAT if kw.lower() in low]
        if hits:
            rows.append((i, r.get('xx', ''), name, '；'.join(dict.fromkeys(hits)), r.get('datasource', '')))
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('xx|xx|companyx|xxxx|xsource\n')
    for x in rows:
        f.write('%d|%s|%s|%s|%s\n' % x)
from collections import Counter
c = Counter()
for x in rows:
    for why in x[3].split('；'):
        c[why] += 1
print('xxxx', len(rows), '->', OUT)
for k, v in c.most_common():
    print('  %s: %d' % (k, v))
