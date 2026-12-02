#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xxgovernmentdataxx: 81xxx、xxx、xxxx、xx。"""
import json, re
from collections import Counter

BASE = __import__('os').path.dirname(__import__('os').path.abspath(__file__))
d = json.load(open(BASE + '/data/gov_records.json', encoding='utf-8'))
print('total', len(d))

#
seg = Counter(x['phone'][:1] for x in d)
print('phone first digit:', dict(sorted(seg.items())))
seg2 = Counter(x['phone'][:2] for x in d if x['phone'].startswith('8'))
print('81/82/83... segments:', dict(sorted(seg2.items())))

#
corp_kw = re.compile(r'\b(co|company|ltd|limited|corp|corporation|inc|engineering|works|factory|mfy|manufactory|trading|trade|enterprise|enterprises|service|services|group|industrial|industries|industry|technology|tech|solution|system|supply|supplies|building|construction|electric|electrical|gas|food|security|shipping|marine|transport|logistics|machine|machinery|repair|studio|shop|hg|rg|international|development|design|consultant|consultants|agents|agency|distributor|wholesale|retail|solution|network|electronic|electronics|precision|metal|plastic|print|packaging|warehouse|garage|motor|vehicle|auto|air|fresher|source)\b|company|ltdcompany|xx|xx|xx|xx|enterprise|xaffairs|xx|x$|x$|xx|xx|xx|xx|xx|xx|xx|xx|mfg|xx|xx|xx|xx|xxx|xx|xx|xx|xx|xx|xx|xaffairs|xx|xx|xx|xx|xx|xx|xx', re.I)
personal = [x for x in d if not corp_kw.search(x['company_en'] + ' ' + x['company_zh'])]
print('possible personal/no-corp-word:', len(personal))
for x in personal[:25]:
    print('   ', x['company_en'], '|', x['company_zh'], '|', x['phone'], '|', x['category'])

#
excl = re.compile(r'hospital|clinic|pharmacy|medx|medical|medaffairs|dentist|xx|xmed|xx|xmed|xx|xxx|xx|school|education|training|university|college|xx|xx|lawyer|law|justice|accountant|xx|xaffairs|secretary|companyxx|xxcompany|bank|insurance|securities|investment|fund|finance|xaffairs|credit|xx|xaffairsxx|religion|church|temple|x|xx|church|xx|x|xx|government|civilaffairs|xaffairs|x|x|x$|xxx|association|chamber|xx|SiteG|siteG|yellowpages|yellowpage|publicco|xxxx|xx', re.I)
hits = [x for x in d if excl.search(x['company_en'] + ' ' + x['company_zh'])]
print('excluded-industry keyword hits:', len(hits))
for x in hits[:30]:
    print('   ', x['company_en'][:40], '|', x['company_zh'][:20], '|', x['category'])

#
c = Counter(x['phone'] for x in d)
dup = sum(v-1 for v in c.values() if v>1)
print('duplicate phone rows:', dup, '| unique phones:', len(c))
#
c2 = Counter(re.sub(r'\s+','',(x['company_en']+x['company_zh']).lower()) for x in d)
dup2 = sum(v-1 for v in c2.values() if v>1)
print('duplicate company rows:', dup2, '| unique companies:', len(c2))

#
bad = [x for x in d if not re.fullmatch(r'[2-9]\d{7}', x['phone'])]
print('bad-length phones:', len(bad))
