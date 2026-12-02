# -*- coding: utf-8 -*-
"""xx: xxxxxxx(xxxxxx)xxxxxxxxxxx.
xxx KNOWN xxx(xxxxxxxx), xxxxxx.
xx _blind_audit_hits.csv xxxxxxx.
"""
import sys, re, csv, os
from collections import Counter
sys.path.insert(0, '.')
from _sensitive_v2 import SENS_RE, SAFE_CAT, RETAIL_SAFE
import ban_rules
from suppression_filter import build_suppression, phone8, HISTORY
from _human2_bad_names import norm

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
sup = build_suppression(HISTORY)

hits = []
for i, r in enumerate(rows, 1):
    name = norm(r.get('companyxx', ''))
    cat = (r.get('xx') or r.get('xx') or '').strip()
    phone = r.get('phone', '')
    mail = r.get('email', '')
    link = r.get('xsourcexx', '')
    why = []
    res = ban_rules.is_mine(name, mail, link, cat)
    if res:
        why.append('xxx:%s|%s' % (res[0], res[1]))
    if phone8(phone) in sup.phones:
        why.append('xxxxxxx')
    h = [k for k, rex in SENS_RE.items() if rex.search(name)]
    if h:
        if not (cat in SAFE_CAT and RETAIL_SAFE.search(name)):
            why.append('xx:' + '+'.join(h))
    if cat not in SAFE_CAT:
        why.append('xxxxx[%s]' % cat)
    if why:
        hits.append((i, name, cat, '+'.join(why), phone, link))

print('x %d | xxxx %d' % (len(rows), len(hits)))
c = Counter()
for _, _, _, why, _, _ in hits:
    for k in why.split('+'):
        c[k.split('[')[0].split(':')[0]] += 1
for k, n in c.most_common():
    print('  %5d %s' % (n, k))

p = os.path.join(OUT, '_blind_audit_hits.csv')
with open(p, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['xx', 'companyx', 'xx', 'xxxx', 'phone', 'xsource'])
    for row in hits:
        w.writerow(row)
print('xx:', p)
print('\n===== xx =====')
for i, n, cat, why, phone, link in hits:
    print('%d|%s|%s|%s' % (i, n, cat, why))
