#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""合规版1万条: 1455条已核验协会数据 + 三个不在HR清单的政府源(食安中心/保安护卫/海事处)。

HR明列排除的政府站(报告第76行): bd.gov.hk / emsd.gov.hk / wastereduction.gov.hk / data.gov.hk
本脚本使用的政府源域名(均不在上述清单):
  - www.ftp.cfs.gov.hk  食安中心-注册食物进口商及分销商
  - www.sb.gov.hk       保安及护卫服务业管理局-持牌保安公司
  - www.mardep.gov.hk   海事处-航运名录

输出: data/final_nongov_10000.json  字段同交付格式。
"""
import json, re, os
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))

# ---------- 排除规则(复用已验证版本) ----------
EXCLUDE = re.compile(
    r'醫院|診所|藥房|藥行|醫療|醫務|牙醫|牙科|中醫|西醫|healthcare|medical|hospital|clinic|pharmacy|dental|'
    r'pharma|medicine|medic\b|medication|medicare|biotech|nutrition|nutri\b|diagnostic|herb|health|healthy|\bwellness\b|'
    r'藥業|醫藥|製藥|藥品|藥|保健|健康|生命科學|生物科技|檢測中心|食療|'
    r'律師|法律|lawyer|legal|solicitor|barrister|'
    r'補習|學校|教育|培訓|大學|學院|幼稚|幼兒|school|education|training|university|college|tutorial|'
    r'academy|gymnastics|ballet|舞蹈|體操|藝術中心|music school|'
    r'教會|寺廟|教堂|道教|佛教|church|temple|'
    r'銀行|保險|證券|金融|財務|信貸|放債|bank|insurance|securit|financ|'
    r'\binvestment\b|\bassets?\b|\bcapital\b|\bfund\b|\bventures?\b|\bwealth\b|'
    r'投資|資產|財富|基金|創投|融資|'
    r'秘書|公司註冊|secretarial|company registration|'
    r'政府|民政|政務|生產力促進局|協會|商會|工會|聯合會|總會|基金會|government|association|chamber|federation|'
    r'council|union|board|bureau|foundation|society|'
    r'黃頁|yellow.?page|openrice|'
    r'控股集團|跨國|multinational|holdings group', re.I)

PURE_INVEST = re.compile(r'投資有限公司$|投資控股|國際投資|INVESTMENT(S)?\s+(CO\.?\s*)?(LTD|LIMITED)?\s*$|HOLDINGS?\s+(LTD|LIMITED)?\s*$|投資集團', re.I)
REAL_KW = re.compile(r'工程|實業|製造|貿易|電|水|機|building|engineering|trading|manufactur|industrial|works|service|electrical|gas|food|shipping|marine|vehicle|security|construction', re.I)

GIANT = re.compile(
    r'\b(pccw|hkt|hong kong telecommunications|csl|1010|china mobile|china unicom|china telecom|'
    r'siemens|philips|panasonic|sony|samsung|lg |hitachi|toshiba|mitsubishi|dell|ibm|hp |cisco|'
    r'dhl|fedex|ups |maersk|coca.?cola|pepsi|nestle|unilever|procter|p&g|walmart|carrefour|'
    r'hsbc|standard chartered|hang seng|boc |bank of china|aia|axa|prudential|manulife|'
    r'cathay pacific|dragonair|hk express| leasing| adel| swire|jardine|cheung kong|hbar|'
    r'china resources|crc |sinopec|petrochina|lenovo|huawei|xiaomi|tencent|alibaba|jd\.com|'
    r'schneider|newtech technology holdings|uni-president|統一企業|little sheep|小肥羊|'
    r'yum brands|nutribeyond|紐贔康)\b', re.I)

PURE_CONSULT = re.compile(r'\bconsulting\b|\bconsultants?\b|顧問|咨詢|諮詢', re.I)
CONSULT_KEEP = re.compile(r'工程|建築|貨運|運輸|電氣|機電|engineer|construct|freight|logistics|shipping', re.I)
FINANCE_STRICT = re.compile(
    r'wealth management|asset management|investment management|'
    r'financial services|融盈|創富投資|投資管理|財富管理|資產管理|投資咨詢|投资谘询', re.I)
DIRTY_NAME = re.compile(
    r'^(電話|傳真|tel|fax|電話號|地址|email|電郵|網址|http|www\.|\(852\)|contact|聯絡|手機|whatsapp|mobile|phone)\b|'
    r'電話\s*(telephone)?|傳真\s*(fax)?|^\(?852\)?[\s\-]*\d|\bwhatsapp\b|\bhttp', re.I)

# HR明列排除的政府域名(硬黑名单, 防止误混入)
BANNED_DOMAINS = re.compile(
    r'bd\.gov\.hk|emsd\.gov\.hk|wastereduction\.gov\.hk|data\.gov\.hk|'
    r'yelo|hktdc|hktb|partnernet|sourcing|tid\.gov\.hk|chamber\.org|cma\.org|'
    r'openrice|yellow.?page|yp\.com\.hk|mihuiii|fsica|hkfemc|hksme|google', re.I)

# 允许使用的政府源(域名不在HR清单)
ALLOWED_GOV_SRC = {
    '香港食安中心-注册食物进口商及分销商',
    '香港保安及护卫服务业管理局-持牌保安公司',
    '香港海事处-航运名录',
}


def is_excluded(en, zh):
    full = (en or '') + ' ' + (zh or '')
    if EXCLUDE.search(full):
        return True
    if PURE_INVEST.search(full) and not REAL_KW.search(full):
        return True
    return False


def valid_phone(p):
    return bool(re.fullmatch(r'[23569]\d{7}', p))


def clean_name(s):
    return re.sub(r'\s+', ' ', (s or '').strip()).strip(' ",')


def company_key(en, zh):
    base = en if (en or '').strip() else zh
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', (base or '').lower())


records = []
seen_phone = set()
seen_company = set()
addr_company = {}
stats = Counter()
total_target = 10000


def accept(en, zh, phone, source, url, category, addr='', licence=''):
    global records
    en, zh = clean_name(en), clean_name(zh)
    if not (en or zh) or not valid_phone(phone):
        return False
    if not url or not url.strip():
        stats['empty_url'] += 1
        return False
    if BANNED_DOMAINS.search(url):
        stats['banned_domain'] += 1
        return False
    if is_excluded(en, zh):
        stats['excluded'] += 1
        return False
    if GIANT.search(en):
        stats['giant_excluded'] += 1
        return False
    if FINANCE_STRICT.search((en or '') + ' ' + (zh or '')):
        stats['finance_excluded'] += 1
        return False
    if PURE_CONSULT.search(en) and not CONSULT_KEEP.search((en or '') + ' ' + (zh or '')):
        stats['consult_excluded'] += 1
        return False
    if DIRTY_NAME.search(en) or DIRTY_NAME.search(zh):
        stats['dirty_name'] += 1
        return False
    if phone in seen_phone or company_key(en, zh) in seen_company:
        stats['dup'] += 1
        return False
    ak = re.sub(r'\s+', '', addr).lower()
    ck = company_key(en, zh)
    if len(ak) > 12 and ak in addr_company:
        prev = addr_company[ak]
        if prev in ck or ck in prev or (len(ck) > 8 and len(prev) > 8 and ck[:12] == prev[:12]):
            stats['same_addr_dup'] += 1
            return False
    seen_phone.add(phone)
    seen_company.add(ck)
    if len(ak) > 12:
        addr_company[ak] = ck
    typ = '固話' if phone[0] in '23' else '手機'
    name = (en + ' ' + zh) if (en and zh and en.lower() != zh.lower()) else (en or zh)
    records.append({
        '公司名稱': name,
        '電話': '+852 ' + phone[:4] + ' ' + phone[4:],
        '號碼類型': typ,
        '郵箱': '',
        '數據源': source,
        '來源鏈接': url,
        '類別': category,
        '_rawphone': phone,
        '_address': addr,
        '_licence': licence,
    })
    stats[source] += 1
    return True


# 1. 纳入已核验的1455条协会数据
assoc = json.load(open(os.path.join(BASE, 'data', 'final_nongov.json'), encoding='utf-8'))
for x in assoc:
    p = re.sub(r'\D', '', x.get('_rawphone', ''))
    if len(p) == 8:
        accept(x['公司名稱'], '', p, x['數據源'], x['來源鏈接'], x['類別'])
print('after assoc:', len(records))

# 1b. 纳入本轮新抓取的合规协会源(458条)
try:
    newassoc = json.load(open(os.path.join(BASE, 'data', 'new_sources_v3_uniq.json'), encoding='utf-8'))
    for x in newassoc:
        p = re.sub(r'\D', '', x.get('phone', ''))
        if len(p) == 8:
            accept(x.get('company_en',''), x.get('company_zh',''), p,
                   x['source'], x['source_url'], x['category'], x.get('address',''))
    print('after new assoc:', len(records))
except FileNotFoundError:
    print('no new assoc file')

# 2. 合规政府源
gov = json.load(open(os.path.join(BASE, 'data', 'gov_records.json'), encoding='utf-8'))
by_src = defaultdict(list)
for x in gov:
    if x['source'] in ALLOWED_GOV_SRC:
        by_src[x['source']].append(x)

# 配额: 补足到1万。协会约1445, 政府需约8555。来源分散,降低单一源风险。
quota = {
    '香港食安中心-注册食物进口商及分销商': 7600,
    '香港保安及护卫服务业管理局-持牌保安公司': 1300,
    '香港海事处-航运名录': 540,
}
# 显式顺序: 食安最后取,让小源先进,保证来源多元
src_order = [
    '香港保安及护卫服务业管理局-持牌保安公司',
    '香港海事处-航运名录',
    '香港食安中心-注册食物进口商及分销商',
]
for src in src_order:
    rows = by_src.get(src, [])
    cap = quota.get(src, 0)
    n = 0
    for x in rows:
        if len(records) >= total_target:
            break
        if n >= cap:
            break
        if accept(x['company_en'], x['company_zh'], x['phone'], src,
                  x['source_url'], x['category'], x.get('address', ''), x.get('licence', '')):
            n += 1
    print(f'  {src}: took {n} (avail {len(rows)})')

print('TOTAL:', len(records))
print('stats:', dict(stats))

json.dump(records, open(os.path.join(BASE, 'data', 'final_nongov_10000.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
