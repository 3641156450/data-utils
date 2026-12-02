#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""QA"xxxxsource"xxxxxxx - xxxxxxxxx。"""
import json, re
from collections import Counter, defaultdict

d = json.load(open('data/final_nongov_10000.json', encoding='utf-8'))

#
print('=' * 70)
print('xxx: xsourcexx (HRxxxxxxxxx)')
print('=' * 70)
HR_LISTED = [
    'bd.gov.example', 'emsd.gov.example', 'wastereduction.gov.example', 'opendata.example',  # governmentx(xxxx)
    'fsica.org.example', 'hkfemc.org', 'hksme.org',                            # chamberx
    'yp.com.rg', 'mihuiii.com', 'siteG', 'google',                     # yellowpages/xx/xx
    'yelo.rg', 'partnernet.hktb.com', 'sourcing.siteH.com', 'hktb.com',
    'tid.gov.example', 'chamber.org.example', 'cma.org.example',
]
def domain(u):
    m = re.search(r'https?://([^/]+)', u or '')
    return m.group(1).lower() if m else '(x)'
src_domains = Counter(domain(x['xsourcexx']) for x in d)
hit_src = []
for dom, n in src_domains.items():
    hit = [s for s in HR_LISTED if s in dom]
    flag = '❌xx:' + ','.join(hit) if hit else '✅xxxx'
    print(f'  {n:5d}  {dom:32s} {flag}')
    if hit:
        hit_src.append(dom)
print(f'xsourcexxxx: {sum(src_domains[x] for x in hit_src)}')

#
print()
print('=' * 70)
print('xxx: xxxx (HRxxxx, xxxxxx)')
print('=' * 70)
INDUSTRY = {
    'medical/medx/xx': r'pharma|medicine|medic\b|biotech|nutrition|nutri\b|diagnostic|herb|clinic|hospital|dental|'
                   r'medx|medmed|pharma|medx|pharmacy|medx|medical|medaffairs|clinic|hospital|dentist|xx|xmed|xmed|xx|xx|xxxx|xxxx|xxxx|xx',
    'law': r'lawyer|law|lawyer|legal|solicitor|barrister|attorney|notary',
    'education': r'xx|school|education|training|university|college|xx|xx|school|education|training|university|college|tutorial|academy',
    'religion': r'church|temple|church|xx|xx|church|temple|seminary',
    'finance': r'bank|insurance|securities|finance|xaffairs|credit|xx|bank|insurance|securit|financ|'
          r'wealth|asset management|investment management|capital ventures|private equity|hedge fund|'
          r'investment|xx|xx|fund|xx|xx|xxxx|xxxx',
    'secretary/xx': r'secretary|companyxx|secretarial|company registration|company secretary',
    'government/associationchamber': r'government|civilaffairs|xaffairs|xxxxxx|association|chamber|xx|xxx|xx|fundx|government|association|chamber|'
                r'federation|council|union|bureau|foundation|society|department|authority|commission',
    'yellowpages/xx': r'yellowpages|yellow.?page|siteG',
    'publicco/xx': r'pccw|hong kong telecommunications|csl|china mobile|china unicom|china telecom|siemens|philips|'
              r'panasonic|sony|samsung|hitachi|toshiba|mitsubishi|dell|ibm|cisco|dhl|fedex|maersk|coca.?cola|'
              r'pepsi|nestle|unilever|procter|walmart|carrefour|hsbc|standard chartered|hang seng|bank of china|'
              r'aia|axa|prudential|manulife|cathay pacific|dragonair|swire|jardine|cheung kong|china resources|'
              r'sinopec|petrochina|lenovo|huawei|xiaomi|tencent|alibaba|schneider|uni-president|xxenterprise|xxx',
}
#
REAL = re.compile(r'xx|xx|xx|xx|xx|xx|mfg|xx|xx|xx|xx|x|xx|xx|xx|xx|'
                  r'plastic|metal|electric|engineer|trading|manufactur|industrial|food|works|technology|'
                  r'precision|fabricat|machine|construction|garment|textile|optical|watch|jewel|shipping|marine|security', re.I)

total_hits = 0
for cat, pat in INDUSTRY.items():
    rx = re.compile(pat, re.I)
    hits = [x for x in d if rx.search(x['companyxx'])]
    real_hits = [x for x in hits if REAL.search(x['companyxx'])]
    pure_hits = [x for x in hits if not REAL.search(x['companyxx'])]
    print(f'\n--- {cat}: xx {len(hits)} (xxxx{len(real_hits)} / xxx{len(pure_hits)}) ---')
    for x in pure_hits[:25]:
        print(f"    [{x['xx']}] {x['companyxx'][:52]} | {x['phone']}")
    if len(pure_hits) > 25:
        print(f'    ...xx {len(pure_hits)-25} x')
    total_hits += len(pure_hits)

print(f'\nxxxxxxxx(xxx): {total_hits}')
