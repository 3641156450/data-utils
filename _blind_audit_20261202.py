# -*- coding: utf-8 -*-
"""盲审: 用最严敏感尺子(举证责任反转)对当前交付件独立扫一遍.
不复用 KNOWN 旧行号(六轮补量后已漂移), 只用规则本身.
输出 _blind_audit_hits.csv 供人工逐条判定.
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
    name = norm(r.get('公司名稱', ''))
    cat = (r.get('类别') or r.get('類別') or '').strip()
    phone = r.get('電話', '')
    mail = r.get('郵箱', '')
    link = r.get('來源鏈接', '')
    why = []
    res = ban_rules.is_mine(name, mail, link, cat)
    if res:
        why.append('硬规则:%s|%s' % (res[0], res[1]))
    if phone8(phone) in sup.phones:
        why.append('抑制表已交付号')
    h = [k for k, rex in SENS_RE.items() if rex.search(name)]
    if h:
        if not (cat in SAFE_CAT and RETAIL_SAFE.search(name)):
            why.append('敏感:' + '+'.join(h))
    if cat not in SAFE_CAT:
        why.append('类别拿不准[%s]' % cat)
    if why:
        hits.append((i, name, cat, '+'.join(why), phone, link))

print('总 %d | 盲审命中 %d' % (len(rows), len(hits)))
c = Counter()
for _, _, _, why, _, _ in hits:
    for k in why.split('+'):
        c[k.split('[')[0].split(':')[0]] += 1
for k, n in c.most_common():
    print('  %5d %s' % (n, k))

p = os.path.join(OUT, '_blind_audit_hits.csv')
with open(p, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['行号', '公司名', '类别', '命中原因', '电话', '来源'])
    for row in hits:
        w.writerow(row)
print('清单:', p)
print('\n===== 明细 =====')
for i, n, cat, why, phone, link in hits:
    print('%d|%s|%s|%s' % (i, n, cat, why))
