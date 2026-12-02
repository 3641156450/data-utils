#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""诊断政府数据质量: 81转接段、个人名、排除行业、重复。"""
import json, re
from collections import Counter

BASE = __import__('os').path.dirname(__import__('os').path.abspath(__file__))
d = json.load(open(BASE + '/data/gov_records.json', encoding='utf-8'))
print('total', len(d))

# 1. 号码段分布
seg = Counter(x['phone'][:1] for x in d)
print('phone first digit:', dict(sorted(seg.items())))
seg2 = Counter(x['phone'][:2] for x in d if x['phone'].startswith('8'))
print('81/82/83... segments:', dict(sorted(seg2.items())))

# 2. 个人名(无公司标识词) - 英文公司名不含公司后缀词
corp_kw = re.compile(r'\b(co|company|ltd|limited|corp|corporation|inc|engineering|works|factory|mfy|manufactory|trading|trade|enterprise|enterprises|service|services|group|industrial|industries|industry|technology|tech|solution|system|supply|supplies|building|construction|electric|electrical|gas|food|security|shipping|marine|transport|logistics|machine|machinery|repair|studio|shop|hg|hk|international|development|design|consultant|consultants|agents|agency|distributor|wholesale|retail|solution|network|electronic|electronics|precision|metal|plastic|print|packaging|warehouse|garage|motor|vehicle|auto|air|fresher|source)\b|公司|有限公司|工程|實業|實業|貿易|企業|服務|商行|行$|廠$|中心|集團|設計|科技|系統|設備|材料|製品|製造|加工|工業|運輸|物流|進出口|五金|電器|電業|氣體|保安|航運|船務|維修|汽車|冷氣|空調|消防|裝修|建築', re.I)
personal = [x for x in d if not corp_kw.search(x['company_en'] + ' ' + x['company_zh'])]
print('possible personal/no-corp-word:', len(personal))
for x in personal[:25]:
    print('   ', x['company_en'], '|', x['company_zh'], '|', x['phone'], '|', x['category'])

# 3. 排除行业关键词
excl = re.compile(r'醫院|診所|藥房|藥行|醫療|醫務|牙醫|牙科|中醫|西医|西醫|驗光|眼鏡店|補習|學校|教育|培訓|大學|學院|幼兒|幼稚|律師|法律|司法|會計師|審計|稅務|秘書|公司註冊|註冊公司|銀行|保險|證券|投資|基金|金融|財務|信貸|放債|財務顧問|宗教|教會|寺廟|廟|道觀|教堂|清真|佛|慈善|政府|民政|政務|處|署|局$|委員會|協會|商會|工會|OpenRice|openrice|黃頁|yellowpage|上市|控股集團|跨國', re.I)
hits = [x for x in d if excl.search(x['company_en'] + ' ' + x['company_zh'])]
print('excluded-industry keyword hits:', len(hits))
for x in hits[:30]:
    print('   ', x['company_en'][:40], '|', x['company_zh'][:20], '|', x['category'])

# 4. 电话重复
c = Counter(x['phone'] for x in d)
dup = sum(v-1 for v in c.values() if v>1)
print('duplicate phone rows:', dup, '| unique phones:', len(c))
# 公司名重复
c2 = Counter(re.sub(r'\s+','',(x['company_en']+x['company_zh']).lower()) for x in d)
dup2 = sum(v-1 for v in c2.values() if v>1)
print('duplicate company rows:', dup2, '| unique companies:', len(c2))

# 5. 号码长度异常
bad = [x for x in d if not re.fullmatch(r'[2-9]\d{7}', x['phone'])]
print('bad-length phones:', len(bad))
