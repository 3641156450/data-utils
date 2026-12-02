# -*- coding: utf-8 -*-
"""xxxxxxx：xxxxxxxxxxxxxxxxxxxx。
xxxxxxxxxxxxxxxx，xxxxxxxx。
"""
import csv, re, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SRC = r'<DELIVERABLES_DIR>\20261202_10000.csv'
OUT = r'<DELIVERABLES_DIR>\_v3_candidates.txt'

_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')

#
PAT = [
#
    ('Green@', 'governmentxxx'), ('greens@', 'governmentxxx'), ('xx', 'governmentxx/xx'),
    ('xxx', 'governmentxxx'), ('xxx', 'governmentxxx'), ('Sports Centre', 'governmentxxx'),
    ('Gymnasium', 'governmentxxx'), ('xxx', 'governmentxxx'), ('xxx', 'governmentxxx'),
    ('xx', 'governmentxx'), ('Civic Centre', 'governmentxxxx'), ('Community Hall', 'governmentxx'),
    ('xxxx', 'xxxx'), ('Estate', 'xx/xx'), ('xx', 'governmentxx'),
    ('Job Centre', 'governmentxxxx'), ('xx', 'xxxx'), ('xx', 'governmentxxxx'),
    ('xx', 'governmentxxxx'), ('Bridge', 'x/xxxx'), ('xx', 'x/xxxx'),
#
    ('Fitness', 'xxxx'), ('24Fitness', 'xxxx'), ('Gym', 'xxxx'),
    ('Yoga', 'xx'), ('xx', 'xx'), ('Pilates', 'xxx'),
    ('xx', 'xx'), ('xx', 'xx'), ('xx', 'xx'), ('xxx', 'xx'),
    ('xx', 'xx'), ('xxx', 'xx'), ('Dance', 'xx'), ('xx', 'xx'),
    ('Climbing', 'xx'), ('xx', 'xx'), ('Diving', 'xx'),
    # religion
    ('Grace', 'religion'), ('Boaz', 'religion'), ('Promised', 'religion'),
    ('church', 'church'), ('church', 'church'), ('church', 'church'), ('x', 'temple'),
    (' Gospel', 'church'), ('Evangelical', 'church'), ('Christian', 'church'),
    (' Christ', 'church'), ('Bethel', 'church'), ('church', 'church'),
    ('xx', 'xchurch'), ('xx', 'religion'), ('xx', 'religion'),
#
    ('Gas Company', 'xxxx/publicco'), ('Mead Johnson', 'xxxenterprise'),
    ('China Unicom', 'publiccoxx'), ('xxxx', 'publiccoxx'), ('China Mobile', 'publiccoxx'),
    ('China Telecom', 'publiccoxx'), ('China Shipping', 'publiccoxx'),
    ('Maersk', 'xxxenterprise'), ('Coca-Cola', 'xxxenterprise'), ('Tait (Hk)', 'publiccoxxx'),
    ('Kraft Foods', 'xxxenterprise'), ('H KT', 'publiccoxx'), ('PCCW', 'publiccoxx'),
    ('xx', 'xxxx'), ('xxxx', 'xxxx'), ('xx', 'xxxx'),
#
    ('Now TV', 'mediaxx'), ('Television', 'mediaxx'), ('xxx', 'mediaxx'),
    ('xx', 'xx'), ('Broadcast', 'media'),
#
    ('xx', 'xxxx'), ('Transportation', 'xx'), ('xx', 'xxxx'),
#
    ('xx', 'xxxx'), ('Employment', 'xxxx'), ('xx', 'xxxx'),
#
    ('Dr.', 'doctorclinic'), ('Doctor', 'doctorclinic'), ('clinic', 'clinic'), ('Clinic', 'clinic'),
    ('Medical', 'medical'), ('medical', 'medical'), ('pharmacy', 'pharmacy'), ('Pharmacy', 'pharmacy'),
    ('xx', 'xxxx'), ('xx', 'xxxx'), ('xx', 'xxxx'),
    ('xx', 'xxxx'), ('xx', 'xx'), ('xx', 'xx'),
#
    ('bank', 'bankfinance'), ('Bank', 'bankfinance'), ('finance', 'finance'),
    ('Insurance', 'insurance'), ('insurance', 'insurance'), ('xx', 'xx'), ('Accounting', 'xx'),
    ('lawyer', 'lawyer'), ('Lawyer', 'lawyer'), ('secretary', 'secretarycompany'), ('Secretary', 'secretarycompany'),
    # funeral
    ('xx', 'funeral'), ('xx', 'funeral'), ('xxx', 'xxx'),
]

rows = []
with open(SRC, 'r', encoding='utf-8-sig', newline='') as f:
    rd = csv.DictReader(f)
    for i, r in enumerate(rd, 1):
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
