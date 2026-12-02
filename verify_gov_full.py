#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xxxsourcexxxx: xxxxx companyx+phone xxxxxxxsourcedataxx。"""
import json, re, csv, os
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(BASE, 'data', 'gov_samples')
d = json.load(open(BASE + '/data/final_10000.json', encoding='utf-8'))

#
idx = {}

def index(phone_raw, names):
    tel = str(phone_raw or '')
    tel = tel.replace('+852', '').replace('(852)', '')
#
    for t in re.findall(r'\d{4}[\s\-]?\d{4}', tel):
        p = re.sub(r'\D', '', t)
        if len(p) == 8:
            idx.setdefault(p, set()).update([n for n in names if n and str(n).strip()])
#
    for m in re.finditer(r'(?<!\d)(\d{8})(?!\d)', tel):
        idx.setdefault(m.group(1), set()).update([n for n in names if n and str(n).strip()])

#
raw = json.load(open(os.path.join(S, 'electrical.json'), encoding='utf-8-sig'))
h = raw['Header']; ei, zi, ti = h.index('English Name'), h.index('Chinese Name'), h.index('Telephone')
for r in raw['Data']:
    index(r[ti], [r[ei], r[zi]])
#
raw = json.load(open(os.path.join(S, 'lift.json'), encoding='utf-8-sig'))
for r in raw['Data']:
    index(r[4], [r[0], r[1]])
#
for x in json.load(open(os.path.join(S, 'food_importers.json'), encoding='utf-8-sig')):
    index(x.get('telNo'), [x.get('enBusName'), x.get('cnBusName')])

def read_csv(path):
    for enc in ('utf-8-sig', 'big5', 'cp950', 'gb18030', 'latin-1'):
        try:
            return list(csv.reader(open(path, encoding=enc)))
        except Exception:
            continue
    return []

#
rows = read_csv(os.path.join(S, 'security.csv'))
for r in rows[1:]:
    if len(r) >= 6:
        index(r[5], [r[0]])
#
rows = read_csv(os.path.join(S, 'shipping.csv'))
if rows:
    hdr = [x.strip() for x in rows[0]]
    ni = 0; ti = hdr.index('Telephone Number') if 'Telephone Number' in hdr else 4
    for r in rows[1:]:
        if len(r) > ti:
            index(r[ti], [r[ni]])
#
rows = read_csv(os.path.join(S, 'veh_workshop.csv'))
if rows:
    hdr = rows[0]
    ei = next((i for i, x in enumerate(hdr) if 'English' in x and 'Name' in x), 2)
    zi = next((i for i, x in enumerate(hdr) if 'Traditional' in x and 'Name' in x), 1)
    ti = next((i for i, x in enumerate(hdr) if 'Telephone' in x), 9)
    for r in rows[1:]:
        if len(r) > ti:
            index(r[ti], [r[ei], r[zi]])
#
rows = read_csv(os.path.join(S, 'gas_contractor.csv'))
if rows:
    hdr = rows[0]
    ei = next((i for i, x in enumerate(hdr) if 'English Company' in x), 1)
    zi = next((i for i, x in enumerate(hdr) if 'Chinese Company' in x), 2)
    ti = next((i for i, x in enumerate(hdr) if 'Telephone' in x), 5)
    for r in rows[1:]:
        if len(r) > ti:
            index(r[ti], [r[ei], r[zi]])

print('source index size:', len(idx))

def norm(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', str(s).lower())

#
ok = miss_phone = miss_name = 0
miss_examples = []
gov_src = [k for k in set(x['datasource'] for x in d) if 'the region' in k]
for x in d:
    if x['datasource'] not in gov_src:
        continue  # associationdataxxxx
    p = x['_rawphone']
    names = idx.get(p, set())
    if not names:
        miss_phone += 1
        if len(miss_examples) < 10:
            miss_examples.append(('PHONE', x['companyxx'][:45], p, x['datasource']))
        continue
#
    nameparts = x['companyxx'].split()
    nm = norm(x['companyxx'])
    matched = False
    for s in names:
        ns = norm(s)
        if not ns:
            continue
        if ns == nm or ns in nm or nm in ns or any(norm(part) == ns for part in nameparts if len(norm(part)) > 3):
            matched = True
            break
    if matched:
        ok += 1
    else:
        miss_name += 1
        if len(miss_examples) < 10:
            miss_examples.append(('NAME', x['companyxx'][:45], p, list(names)[:2]))

gov_n = sum(1 for x in d if x['datasource'] in gov_src)
print(f'governmentsourcexx: {gov_n} | xxxx: {ok} | phonexxx: {miss_phone} | xxxxx: {miss_name}')
print(f'xxxxx: {round(ok/gov_n*100, 2)} %')
for e in miss_examples:
    print('  MISS', e)
