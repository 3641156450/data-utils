# -*- coding: utf-8 -*-
"""核对第二遍人工读出的品牌表：实际命中交付件哪些、有无误伤。"""
import csv, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
from _pass2_brand_names import BRAND_EXACT, BRAND_FEAT, KEEP_NAMES
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
idx = {}
for i, r in enumerate(rows, 1):
    idx.setdefault(dec(r.get('公司名稱', '')).strip(), []).append((i, r.get('類別', '')))

exact_set = set(BRAND_EXACT)
hits, missing = [], []
for nm in sorted(exact_set):
    if nm in KEEP_NAMES:
        continue
    if nm in idx:
        for i, cat in idx[nm]:
            hits.append((i, nm, cat, '精确'))
    else:
        missing.append(nm)
feat_re = [re.compile(w, re.I) for w in BRAND_FEAT]
feat_hits = []
for i, r in enumerate(rows, 1):
    nm = dec(r.get('公司名稱', '')).strip()
    if nm in KEEP_NAMES or nm in exact_set:
        continue
    for rex in feat_re:
        if rex.search(nm):
            feat_hits.append((i, nm, r.get('類別', ''), '特征:' + rex.pattern))
            break
with open(os.path.join(OUT, '_pass2_brand_hits.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f); w.writerow(['行号','公司名','类别','命中'])
    for h in sorted(hits + feat_hits):
        w.writerow(h)
print('精确命中 %d | 特征命中 %d | 表内未出现(空打) %d' % (len(hits), len(feat_hits), len(missing)))
print('=== 空打(表里写了但不在交付件) ===')
for nm in missing:
    print('  ', nm)
print('=== 特征命中明细(需人工核对误伤) ===')
for h in sorted(feat_hits):
    print('  %d|%s|%s|%s' % h)
