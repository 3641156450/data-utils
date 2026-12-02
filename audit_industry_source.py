#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""HR"行业及来源"双维度全量核查 - 逐条列出命中供甄别。"""
import json, re
from collections import Counter, defaultdict

d = json.load(open('data/final_nongov_10000.json', encoding='utf-8'))

# ========== 维度一: 来源 ==========
print('=' * 70)
print('维度一: 来源核查 (HR清单列明的排除网站)')
print('=' * 70)
HR_LISTED = [
    'bd.gov.hk', 'emsd.gov.hk', 'wastereduction.gov.hk', 'data.gov.hk',  # 政府类(清单点名)
    'fsica.org.hk', 'hkfemc.org', 'hksme.org',                            # 商会类
    'yp.com.hk', 'mihuiii.com', 'openrice', 'google',                     # 黄页/搜索/点评
    'yelo.hk', 'partnernet.hktb.com', 'sourcing.hktdc.com', 'hktb.com',
    'tid.gov.hk', 'chamber.org.hk', 'cma.org.hk',
]
def domain(u):
    m = re.search(r'https?://([^/]+)', u or '')
    return m.group(1).lower() if m else '(空)'
src_domains = Counter(domain(x['來源鏈接']) for x in d)
hit_src = []
for dom, n in src_domains.items():
    hit = [s for s in HR_LISTED if s in dom]
    flag = '❌踩线:' + ','.join(hit) if hit else '✅不在清单'
    print(f'  {n:5d}  {dom:32s} {flag}')
    if hit:
        hit_src.append(dom)
print(f'来源踩线条数: {sum(src_domains[x] for x in hit_src)}')

# ========== 维度二: 行业 ==========
print()
print('=' * 70)
print('维度二: 行业核查 (HR排除行业, 逐条列出命中)')
print('=' * 70)
INDUSTRY = {
    '医疗/药业/保健': r'pharma|medicine|medic\b|biotech|nutrition|nutri\b|diagnostic|herb|clinic|hospital|dental|'
                   r'藥業|醫藥|製藥|藥品|藥房|藥行|醫療|醫務|診所|醫院|牙醫|牙科|中醫|西醫|保健|健康|生命科學|生物科技|檢測中心|食療',
    '法律': r'律師|法律|lawyer|legal|solicitor|barrister|attorney|notary',
    '教育': r'補習|學校|教育|培訓|大學|學院|幼稚|幼兒|school|education|training|university|college|tutorial|academy',
    '宗教': r'教會|寺廟|教堂|道教|佛教|church|temple|seminary',
    '金融': r'銀行|保險|證券|金融|財務|信貸|放債|bank|insurance|securit|financ|'
          r'wealth|asset management|investment management|capital ventures|private equity|hedge fund|'
          r'投資|資產|財富|基金|創投|融資|財富管理|資產管理',
    '秘书/注册': r'秘書|公司註冊|secretarial|company registration|company secretary',
    '政府/协会商会': r'政府|民政|政務|生產力促進局|協會|商會|工會|聯合會|總會|基金會|government|association|chamber|'
                r'federation|council|union|bureau|foundation|society|department|authority|commission',
    '黄页/点评': r'黃頁|yellow.?page|openrice',
    '上市/跨国': r'pccw|hong kong telecommunications|csl|china mobile|china unicom|china telecom|siemens|philips|'
              r'panasonic|sony|samsung|hitachi|toshiba|mitsubishi|dell|ibm|cisco|dhl|fedex|maersk|coca.?cola|'
              r'pepsi|nestle|unilever|procter|walmart|carrefour|hsbc|standard chartered|hang seng|bank of china|'
              r'aia|axa|prudential|manulife|cathay pacific|dragonair|swire|jardine|cheung kong|china resources|'
              r'sinopec|petrochina|lenovo|huawei|xiaomi|tencent|alibaba|schneider|uni-president|統一企業|小肥羊',
}
# 实业保留词(命中行业词但明显是实业名号的, 甄别时参考)
REAL = re.compile(r'塑膠|金屬|電器|電業|食品|實業|製造|工程|貿易|五金|製品|廠|科技|建築|制冷|空調|'
                  r'plastic|metal|electric|engineer|trading|manufactur|industrial|food|works|technology|'
                  r'precision|fabricat|machine|construction|garment|textile|optical|watch|jewel|shipping|marine|security', re.I)

total_hits = 0
for cat, pat in INDUSTRY.items():
    rx = re.compile(pat, re.I)
    hits = [x for x in d if rx.search(x['公司名稱'])]
    real_hits = [x for x in hits if REAL.search(x['公司名稱'])]
    pure_hits = [x for x in hits if not REAL.search(x['公司名稱'])]
    print(f'\n--- {cat}: 命中 {len(hits)} (含实业词{len(real_hits)} / 纯命中{len(pure_hits)}) ---')
    for x in pure_hits[:25]:
        print(f"    [{x['類別']}] {x['公司名稱'][:52]} | {x['電話']}")
    if len(pure_hits) > 25:
        print(f'    ...还有 {len(pure_hits)-25} 条')
    total_hits += len(pure_hits)

print(f'\n纯行业词命中合计(需甄别): {total_hits}')
