# -*- coding: utf-8 -*-
r"""xxxx/xxxxxx：xxxxxthe region+xxxxxxxxxxxxxx。"""
import csv
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))
from _human2_bad_names import norm
from _final_read_keep import KEEP_SET

WORDS = [
    'xxx', 'starbucks', 'xxx', 'pizzahut', 'xxx', 'xxx', 'mcdonald',
    'xxx', 'yoshinoya', 'xxx', 'xx', 'xx', 'xxxx', 'xxx',
    'xx', 'xxxx', 'xxx', 'burgerking', 'coach', 'michaelkors', 'gucci',
    'chanel', 'prada', 'armani', 'louisvuitton', 'hermes', 'xxx', 'burberry',
    'versace', 'xxx', 'dior', 'xx', 'fendi', 'celine', 'givenchy', 'xxx',
    'balenciaga', 'xxxx', 'nike', 'adidas', 'xxxx', 'newbalance',
    'skechers', 'xxx', 'converse', 'xx', 'uniqlo', 'xxx', 'zara',
    'forever21', 'dyson', 'xx', 'philips', 'xxx', 'siemens', 'xxx',
    'panasonic', 'sony', 'xx', 'hitachi', 'xx', 'toshiba', 'xx',
    'xx', 'xx', 'xxx', 'xxx', 'xxx', 'xxx', 'xxx', 'xx',
    'maxims', 'cafe de coral', 'fairwood', 'xx', 'xx', 'xx', 'xx',
    'xxx', 'xxx', 'tim ho wan', '_point', 'point', 'xxx', 'xxx',
    'octopus', 'xx', 'xx', 'mtr', 'csl', 'pccw', 'xxxx', 'xxxx',
    'xxxx', 'china mobile', 'xxxx', 'xx', 'hutchison', 'xx',
    'parknshop', 'xx', 'wellcome', 'xxx', 'watsons', 'xx', 'xx',
    'mannings', 'xx', 'sasa', 'xx', 'xx', 'bonjour', 'xxx', 'xxx',
    'xx', 'xxx', 'xxx', 'xxx', 'xx', 'xx', 'xx', 'xx',
    '361x', 'xxxx', 'xxx', 'daphne', 'xx', 'xx', 'belle',
]

cur = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
hits = []
for r in cur:
    nm = r.get('companyxx', '')
    n = norm(nm).replace(' ', '')
    if norm(nm) in KEEP_SET:
        continue
    for w in WORDS:
        if w.replace(' ', '') in n:
            hits.append((nm, w))
            break
print('xxxxxx %d x' % len(hits))
for nm, w in hits:
    print('  %s  <- %s' % (nm, w))
