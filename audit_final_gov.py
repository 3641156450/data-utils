#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xx: xxx1xxxxxxxxx。"""
import json, re, os
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(BASE + '/data/final_10000.json', encoding='utf-8'))
print('=== x1x: xxxxx ===')
print('xx:', len(d))
keys = ['companyxx','phone','numberxx','email','datasource','xsourcexx','xx']
print('xxxx:', all(all(k in x for k in keys) for x in d))

print('\n=== x2x: phonexx ===')
bad = [x for x in d if not re.fullmatch(r'\+852 [2-9]\d{3} \d{4}', x['phone'])]
print('xxxx:', len(bad))
seg81 = [x for x in d if x['_rawphone'].startswith('8')]
print('81/82xxx:', len(seg81))

print('\n=== x3x: numberxxxxx ===')
mtyp = [x for x in d if (x['numberxx']=='xx') != (x['_rawphone'][0] in '23')]
print('xxxx:', len(mtyp))

print('\n=== x4x: xx ===')
pc = Counter(x['_rawphone'] for x in d)
cc = Counter(re.sub(r'[^a-z0-9\u4e00-\u9fff]','',(x['companyxx']).lower()) for x in d)
print('phonexx:', sum(v-1 for v in pc.values() if v>1))
print('companyxxx:', sum(v-1 for v in cc.values() if v>1))

print('\n=== x5x: xxxx ===')
EXCLUDE = re.compile(
    r'hospital|clinic|pharmacy|medx|medical|medaffairs|dentist|xx|xmed|xmed|healthcare|medical|hospital|clinic|pharmacy|dental|'
    r'lawyer|law|lawyer|legal|solicitor|barrister|'
    r'xx|school|education|training|university|college|xx|xx|school|education|training|university|college|tutorial|'
    r'church|temple|church|xx|xx|church|temple|'
    r'bank|insurance|securities|finance|xaffairs|credit|xx|bank|insurance|securit|financ|'
    r'secretary|companyxx|secretarial|'
    r'government|civilaffairs|xaffairs|xxxxxx|association|chamber|xx|xxx|xx|fundx|government|association|chamber|federation|'
    r'council|union|bureau|foundation|society|'
    r'yellowpages|yellow.?page|siteG|xxxx|xx|multinational', re.I)
hits = [x for x in d if EXCLUDE.search(x['companyxx'])]
print('xxxxxx:', len(hits))
for x in hits[:20]:
    print('   ', x['companyxx'][:55], '|', x['datasource'])

print('\n=== x6x: xxxx(yelo/xx18x) ===')
BAN = re.compile(r'yelo|partnernet\.hktb|sourcing\.siteH|tid\.gov\.rg|chamber\.org\.rg|cma\.org\.rg|siteG|yellowpage|yp\.com\.rg|infobel', re.I)
bh = [x for x in d if BAN.search(x['xsourcexx'])]
print('xxxxxx:', len(bh))

print('\n=== x7x: xsourcexx ===')
for k,v in Counter(x['datasource'] for x in d).most_common():
    print('  ', v, k)

print('\n=== x8x: xxxx ===')
for k,v in Counter(x['xx'] for x in d).most_common():
    print('  ', v, k)
