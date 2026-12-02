#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""全量来源配对核验: 每条记录的 公司名+电话 是否真实存在于源数据文件。"""
import json, re, csv, os
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(BASE, 'data', 'gov_samples')
d = json.load(open(BASE + '/data/final_10000.json', encoding='utf-8'))

# 建立 电话 -> {公司名集合} 索引, 覆盖所有政府源
idx = {}

def index(phone_raw, names):
    tel = str(phone_raw or '')
    tel = tel.replace('+852', '').replace('(852)', '')
    # 覆盖: 2627-0010 / 26270010 / 2627 0010 / +85257402658
    for t in re.findall(r'\d{4}[\s\-]?\d{4}', tel):
        p = re.sub(r'\D', '', t)
        if len(p) == 8:
            idx.setdefault(p, set()).update([n for n in names if n and str(n).strip()])
    # 连写的8位(可能前面已带852被去掉)
    for m in re.finditer(r'(?<!\d)(\d{8})(?!\d)', tel):
        idx.setdefault(m.group(1), set()).update([n for n in names if n and str(n).strip()])

# 电业
raw = json.load(open(os.path.join(S, 'electrical.json'), encoding='utf-8-sig'))
h = raw['Header']; ei, zi, ti = h.index('English Name'), h.index('Chinese Name'), h.index('Telephone')
for r in raw['Data']:
    index(r[ti], [r[ei], r[zi]])
# 升降机
raw = json.load(open(os.path.join(S, 'lift.json'), encoding='utf-8-sig'))
for r in raw['Data']:
    index(r[4], [r[0], r[1]])
# 食品
for x in json.load(open(os.path.join(S, 'food_importers.json'), encoding='utf-8-sig')):
    index(x.get('telNo'), [x.get('enBusName'), x.get('cnBusName')])

def read_csv(path):
    for enc in ('utf-8-sig', 'big5', 'cp950', 'gb18030', 'latin-1'):
        try:
            return list(csv.reader(open(path, encoding=enc)))
        except Exception:
            continue
    return []

# 保安
rows = read_csv(os.path.join(S, 'security.csv'))
for r in rows[1:]:
    if len(r) >= 6:
        index(r[5], [r[0]])
# 航运
rows = read_csv(os.path.join(S, 'shipping.csv'))
if rows:
    hdr = [x.strip() for x in rows[0]]
    ni = 0; ti = hdr.index('Telephone Number') if 'Telephone Number' in hdr else 4
    for r in rows[1:]:
        if len(r) > ti:
            index(r[ti], [r[ni]])
# 汽车维修
rows = read_csv(os.path.join(S, 'veh_workshop.csv'))
if rows:
    hdr = rows[0]
    ei = next((i for i, x in enumerate(hdr) if 'English' in x and 'Name' in x), 2)
    zi = next((i for i, x in enumerate(hdr) if 'Traditional' in x and 'Name' in x), 1)
    ti = next((i for i, x in enumerate(hdr) if 'Telephone' in x), 9)
    for r in rows[1:]:
        if len(r) > ti:
            index(r[ti], [r[ei], r[zi]])
# 气体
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

# 对每条最终记录: 电话在索引中 AND 公司名(英文或中文)与源名匹配
ok = miss_phone = miss_name = 0
miss_examples = []
gov_src = [k for k in set(x['數據源'] for x in d) if '香港' in k]
for x in d:
    if x['數據源'] not in gov_src:
        continue  # 协会数据单独核验
    p = x['_rawphone']
    names = idx.get(p, set())
    if not names:
        miss_phone += 1
        if len(miss_examples) < 10:
            miss_examples.append(('PHONE', x['公司名稱'][:45], p, x['數據源']))
        continue
    # 公司显示名可能是 "EN 中文", 拆开分别比对
    nameparts = x['公司名稱'].split()
    nm = norm(x['公司名稱'])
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
            miss_examples.append(('NAME', x['公司名稱'][:45], p, list(names)[:2]))

gov_n = sum(1 for x in d if x['數據源'] in gov_src)
print(f'政府源记录: {gov_n} | 配对成功: {ok} | 电话未命中: {miss_phone} | 名字未命中: {miss_name}')
print(f'配对成功率: {round(ok/gov_n*100, 2)} %')
for e in miss_examples:
    print('  MISS', e)
