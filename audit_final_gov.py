#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""终审: 对最终1万条做多轮静态核验。"""
import json, re, os
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(BASE + '/data/final_10000.json', encoding='utf-8'))
print('=== 第1轮: 总数与字段 ===')
print('总数:', len(d))
keys = ['公司名稱','電話','號碼類型','郵箱','數據源','來源鏈接','類別']
print('字段齐全:', all(all(k in x for k in keys) for x in d))

print('\n=== 第2轮: 电话格式 ===')
bad = [x for x in d if not re.fullmatch(r'\+852 [2-9]\d{3} \d{4}', x['電話'])]
print('格式异常:', len(bad))
seg81 = [x for x in d if x['_rawphone'].startswith('8')]
print('81/82转接段:', len(seg81))

print('\n=== 第3轮: 号码类型一致性 ===')
mtyp = [x for x in d if (x['號碼類型']=='固話') != (x['_rawphone'][0] in '23')]
print('类型不符:', len(mtyp))

print('\n=== 第4轮: 去重 ===')
pc = Counter(x['_rawphone'] for x in d)
cc = Counter(re.sub(r'[^a-z0-9\u4e00-\u9fff]','',(x['公司名稱']).lower()) for x in d)
print('电话重复:', sum(v-1 for v in pc.values() if v>1))
print('公司名重复:', sum(v-1 for v in cc.values() if v>1))

print('\n=== 第5轮: 排除行业 ===')
EXCLUDE = re.compile(
    r'醫院|診所|藥房|藥行|醫療|醫務|牙醫|牙科|中醫|西醫|healthcare|medical|hospital|clinic|pharmacy|dental|'
    r'律師|法律|lawyer|legal|solicitor|barrister|'
    r'補習|學校|教育|培訓|大學|學院|幼稚|幼兒|school|education|training|university|college|tutorial|'
    r'教會|寺廟|教堂|道教|佛教|church|temple|'
    r'銀行|保險|證券|金融|財務|信貸|放債|bank|insurance|securit|financ|'
    r'秘書|公司註冊|secretarial|'
    r'政府|民政|政務|生產力促進局|協會|商會|工會|聯合會|總會|基金會|government|association|chamber|federation|'
    r'council|union|bureau|foundation|society|'
    r'黃頁|yellow.?page|openrice|控股集團|跨國|multinational', re.I)
hits = [x for x in d if EXCLUDE.search(x['公司名稱'])]
print('排除行业命中:', len(hits))
for x in hits[:20]:
    print('   ', x['公司名稱'][:55], '|', x['數據源'])

print('\n=== 第6轮: 排除网站(yelo/清单18项) ===')
BAN = re.compile(r'yelo|partnernet\.hktb|sourcing\.hktdc|tid\.gov\.hk|chamber\.org\.hk|cma\.org\.hk|openrice|yellowpage|yp\.com\.hk|infobel', re.I)
bh = [x for x in d if BAN.search(x['來源鏈接'])]
print('排除网站命中:', len(bh))

print('\n=== 第7轮: 来源分布 ===')
for k,v in Counter(x['數據源'] for x in d).most_common():
    print('  ', v, k)

print('\n=== 第8轮: 类别分布 ===')
for k,v in Counter(x['類別'] for x in d).most_common():
    print('  ', v, k)
