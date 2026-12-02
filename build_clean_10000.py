#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xxassociation+governmentdata,xxxxxxx1xxxxdata。
xx: data/final_10000.json  xxxxxxxx。
"""
import json, csv, re, os
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))

# ---------- xxxx ----------
#
EXCLUDE = re.compile(
    r'hospital|clinic|pharmacy|medx|medical|medaffairs|dentist|xx|xmed|xmed|healthcare|medical|hospital|clinic|pharmacy|dental|'
#
    r'pharma|medicine|medic\b|biotech|nutrition|nutri\b|diagnostic|herb|'
    r'medx|medmed|pharma|medx|med|xx|xx|xxxx|xxxx|xxxx|xx|'
    r'lawyer|law|lawyer|legal|solicitor|barrister|'
    r'xx|school|education|training|university|college|xx|xx|school|education|training|university|college|tutorial|'
    r'church|temple|church|xx|xx|church|temple|'
    r'bank|insurance|securities|finance|xaffairs|credit|xx|bank|insurance|securit|financ|'
#
    r'\binvestment\b|\bassets?\b|\bcapital\b|\bfund\b|\bventures?\b|\bwealth\b|'
    r'investment|xx|xx|fund|xx|xx|'
    r'secretary|companyxx|secretarial|company registration|'
    r'government|civilaffairs|xaffairs|xxxxxx|association|chamber|xx|xxx|xx|fundx|government|association|chamber|federation|'
    r'council|union|board|bureau|foundation|society|'
    r'yellowpages|yellow.?page|siteG|'
    r'xxxx|xx|multinational|holdings group', re.I)

#
PURE_INVEST = re.compile(r'investmentltdcompany$|investmentxx|xxinvestment|INVESTMENT(S)?\s+(CO\.?\s*)?(LTD|LIMITED)?\s*$|HOLDINGS?\s+(LTD|LIMITED)?\s*$|investmentxx', re.I)
REAL_KW = re.compile(r'xx|xx|mfg|xx|x|x|x|.building|engineering|trading|manufactur|industrial|works|service|electrical|gas|food|shipping|marine|vehicle|security|construction', re.I)


def is_excluded(en, zh):
    full = (en or '') + ' ' + (zh or '')
    if EXCLUDE.search(full):
        return True
    if PURE_INVEST.search(full) and not REAL_KW.search(full):
        return True
    return False


def valid_phone(p):
#
    return bool(re.fullmatch(r'[23569]\d{7}', p))


def clean_name(s):
    return re.sub(r'\s+', ' ', (s or '').strip()).strip(' ",')


def company_key(en, zh):
#
    base = en if en.strip() else zh
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', base.lower())


#
GIANT = re.compile(
    r'\b(pccw|hkt|hong kong telecommunications|csl|1010|china mobile|china unicom|china telecom|'
    r'siemens|philips|panasonic|sony|samsung|lg |hitachi|toshiba| Mitsubishi|dell|ibm|hp |cisco|'
    r'dhl|fedex|ups |maersk|coca.?cola|pepsi|nestle|unilever|procter|p&g|walmart|carrefour|'
    r'hsbc|standard chartered|hang seng|boc |bank of china|ai a|axa|prudential|manulife|'
    r'cathay pacific|dragonair|rg express| leasing| adel| swire|jardine|cheung kong|hbar|'
    r'china resources|crc |sinopec|petrochina|lenovo|huawei|xiaomi|tencent|alibaba|jd\.com|'
    r'schneider|newtech technology holdings|uni-president|xxenterprise|little sheep|xxx|'
    r'yum brands|nutribeyond|xxx)\b', re.I)

#
PURE_CONSULT = re.compile(r'\bconsulting\b|\bconsultants?\b|xx|xx|xx', re.I)
CONSULT_KEEP = re.compile(r'xx|xx|xx|xx|xx|xx|engineer|construct|freight|logistics|shipping', re.I)

#
FINANCE_STRICT = re.compile(
    r'wealth management|asset management|investment management|'
    r'financial services|xx|xxinvestment|investmentxx|xxxx|xxxx|investmentxx|investmentxx', re.I)

#
DIRTY_NAME = re.compile(
    r'^(phone|xx|tel|fax|phonex|xx|email|xx|xx|http|www\.|\(852\)|contact|contact|xx|whatsapp|mobile|phone)\b|'
    r'phone\s*(telephone)?|xx\s*(fax)?|^\(?852\)?[\s\-]*\d|\bwhatsapp\b|\bhttp', re.I)


records = []
seen_phone = set()
seen_company = set()
addr_company = {}   # xx -> companyxkey (xxx+xxxx=xcompanyxnumber)
stats = Counter()

def accept(en, zh, phone, source, url, category, addr='', licence=''):
    en, zh = clean_name(en), clean_name(zh)
    if not (en or zh) or not valid_phone(phone):
        return False
#
    if not url or not url.strip():
        stats['empty_url'] += 1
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
#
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
#
    typ = 'xx' if phone[0] in '23' else 'xx'
#
    if en and zh and en.lower() != zh.lower():
        name = en + ' ' + zh
    else:
        name = en or zh
    records.append({
        'companyxx': name,
        'phone': '+852 ' + phone[:4] + ' ' + phone[4:],
        'numberxx': typ,
        'email': '',
        'datasource': source,
        'xsourcexx': url,
        'xx': category,
        '_rawphone': phone,
        '_address': addr,
        '_licence': licence,
    })
    stats[source] += 1
    return True


#
with open(os.path.join(BASE, 'data', 'assoc_contacts.csv'), encoding='utf-8-sig') as f:
    for r in list(csv.reader(f))[1:]:
        if len(r) < 7:
            continue
        m = re.search(r'(\d{4})[\s\-]?(\d{4})', r[1])
        if not m:
            continue
        phone = m.group(1) + m.group(2)
        accept(r[0], '', phone, r[4], r[5], r[6])

assoc_n = len(records)
print('after assoc:', assoc_n)

#
gov = json.load(open(os.path.join(BASE, 'data', 'gov_records.json'), encoding='utf-8'))
by_src = defaultdict(list)
for x in gov:
    by_src[x['source']].append(x)

#
quota = {
    'the regionxxxxx-xxxxxxx': 6100,
    'the regionxxxx-xxxxxxxxxxx': 4400,
    'the regionxxxxxxxxxxx-xxxxcompany': 700,
    'the regionxxxxx-xxxxxxxx': 700,
    'the regionxxx-xxxx': 350,
    'the regionxxxxx-xxxxxxx': 200,
    'the regionxxxxx-xxxxxxxx': 17,
}
total_target = 10000
remaining = total_target - assoc_n
#
src_total = sum(len(v) for v in by_src.values())
for src, rows in by_src.items():
    cap = quota.get(src, 100)
    n = 0
    for x in rows:
        if n >= cap or len(records) >= total_target:
            break
        if accept(x['company_en'], x['company_zh'], x['phone'], src,
                  x['source_url'], x['category'], x['address'], x['licence']):
            n += 1
    print(f'  {src}: took {n} (avail {len(rows)})')

print('TOTAL:', len(records))
print('stats:', dict(stats))

json.dump(records, open(os.path.join(BASE, 'data', 'final_10000.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
