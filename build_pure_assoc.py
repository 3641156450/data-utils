#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xxgovernmentxxdataxx: xxxxassociation/xxxx, xxxxxx.gov.examplegovernmentsource。
HRxxxxxxgovernmentxxxsource, xxxxxxxxxgovernmentxx。
xx: data/final_pure_assoc.json + data/rg_contacts_pure.xlsx/csv
"""
import json, re, os, csv
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

BASE = os.path.dirname(os.path.abspath(__file__))
D = lambda *p: os.path.join(BASE, 'data', *p)

# ---------- xxxx(xxv3xxxxx) ----------
EXCLUDE = re.compile(
    r'hospital|clinic|pharmacy|medx|medical|medaffairs|dentist|xx|xmed|xmed|healthcare|medical|hospital|clinic|pharmacy|dental|'
    r'pharma|medicine|medic\b|medication|medicare|biotech|nutrition|nutri\b|diagnostic|herb|health|healthy|\bwellness\b|'
    r'medx|medmed|pharma|medx|med|xx|xx|xxxx|xxxx|xxxx|xx|'
    r'lawyer|law|lawyer|legal|solicitor|barrister|'
    r'xx|school|education|training|university|college|xx|xx|school|education|training|university|college|tutorial|'
    r'academy|gymnastics|ballet|xx|xx|xxxx|music school|'
    r'church|temple|church|xx|xx|church|temple|'
    r'bank|insurance|securities|finance|xaffairs|credit|xx|bank|insurance|securit|financ|'
    r'\binvestment\b|\bassets?\b|\bcapital\b|\bfund\b|\bventures?\b|\bwealth\b|'
    r'investment|xx|xx|fund|xx|xx|'
    r'secretary|companyxx|secretarial|company registration|'
    r'government|civilaffairs|xaffairs|xxxxxx|association|chamber|xx|xxx|xx|fundx|government|association|chamber|federation|'
    r'council|union|board|bureau|foundation|society|'
    r'yellowpages|yellow.?page|siteG|'
    r'xxxx|xx|multinational|holdings group', re.I)
PURE_INVEST = re.compile(r'investmentltdcompany$|investmentxx|xxinvestment|INVESTMENT(S)?\s+(CO\.?\s*)?(LTD|LIMITED)?\s*$|HOLDINGS?\s+(LTD|LIMITED)?\s*$|investmentxx', re.I)
REAL_KW = re.compile(r'xx|xx|mfg|xx|x|x|x|building|engineering|trading|manufactur|industrial|works|service|electrical|gas|food|shipping|marine|vehicle|security|construction', re.I)
GIANT = re.compile(
    r'\b(pccw|hkt|hong kong telecommunications|csl|1010|china mobile|china unicom|china telecom|'
    r'siemens|philips|panasonic|sony|samsung|lg |hitachi|toshiba|mitsubishi|dell|ibm|hp |cisco|'
    r'dhl|fedex|ups |maersk|coca.?cola|pepsi|nestle|unilever|procter|p&g|walmart|carrefour|'
    r'hsbc|standard chartered|hang seng|boc |bank of china|aia|axa|prudential|manulife|'
    r'cathay pacific|dragonair|rg express| leasing| adel| swire|jardine|cheung kong|hbar|'
    r'china resources|crc |sinopec|petrochina|lenovo|huawei|xiaomi|tencent|alibaba|jd\.com|'
    r'schneider|newtech technology holdings|uni-president|xxenterprise|little sheep|xxx|'
    r'yum brands|nutribeyond|xxx)\b', re.I)
PURE_CONSULT = re.compile(r'\bconsulting\b|\bconsultants?\b|xx|xx|xx', re.I)
CONSULT_KEEP = re.compile(r'xx|xx|xx|xx|xx|xx|engineer|construct|freight|logistics|shipping', re.I)
FINANCE_STRICT = re.compile(r'wealth management|asset management|investment management|financial services|xx|xxinvestment|investmentxx|xxxx|xxxx|investmentxx', re.I)
DIRTY_NAME = re.compile(
    r'^(phone|xx|tel|fax|phonex|xx|email|xx|xx|http|www\.|\(852\)|contact|contact|xx|whatsapp|mobile|phone)\b|'
    r'phone\s*(telephone)?|xx\s*(fax)?|^\(?852\)?[\s\-]*\d|\bwhatsapp\b|\bhttp|'
    r'^(Rm|Room|Suite|Unit|Floor|Flats?|Block|G/F)\b|^\d+/\d|\bBuilding\b|\bCentre\b|\bRoad\b|\bStreet\b', re.I)
#
BANNED = re.compile(
    r'\.gov\.rg|\.gov\b|bd\.gov|emsd|wastereduction|data\.gov|tid\.gov|'
    r'yelo|siteH|hktb|partnernet|sourcing\.hktc|chamber\.org|cma\.org|'
    r'siteG|yellow.?page|yp\.com\.rg|mihuiii|fsica|hkfemc|hksme|google', re.I)


def clean_name(s):
    return re.sub(r'\s+', ' ', (s or '').strip()).strip(' ",')


def phone8(p):
    d = re.sub(r'\D', '', str(p or ''))
    if d.startswith('852'):
        d = d[3:]
    return d[-8:] if len(d) >= 8 else d


def valid(p):
    return bool(re.fullmatch(r'[23569]\d{7}', p))


def key(en, zh):
    base = en if (en or '').strip() else zh
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', (base or '').lower())


def excluded(en, zh):
    full = (en or '') + ' ' + (zh or '')
    if EXCLUDE.search(full):
        return True
    if PURE_INVEST.search(full) and not REAL_KW.search(full):
        return True
    return False


# ---------- xxxxxsource, xxxx ----------
raw = []

#
base = json.load(open(D('pure_assoc_base.json'), encoding='utf-8'))
for x in base:
    raw.append({'en': x.get('companyxx', ''), 'phone': x.get('_rawphone') or phone8(x.get('phone')),
                'url': x.get('xsourcexx', ''), 'src': x.get('datasource', ''), 'cat': x.get('xx', ''),
                'addr': x.get('_address', '')})

#
HF_CAT = [
    (re.compile(r'xx|xx|xx|xx|painting|renovation|construction|contractor|engineering|builder', re.I), 'xxxx'),
    (re.compile(r'mfg|x|manufactur|factory|industrial', re.I), 'mfg'),
    (re.compile(r'xx|xxx|trading|import|export|wholesale', re.I), 'xx'),
    (re.compile(r'xx|xx|shipping|freight|logistics|courier|transport|forwarder', re.I), 'xxxx'),
    (re.compile(r'xx|print|packag|xx', re.I), 'xxxx'),
    (re.compile(r'xx|xx|xx|electric|electronic|machin|xx|automation', re.I), 'xxxx'),
    (re.compile(r'xx|x|food|restaurant|catering|bakery', re.I), 'xxxx'),
    (re.compile(r'xx|xx|xx|garment|textile|apparel|fashion', re.I), 'xxxx'),
    (re.compile(r'xx|jewel|gold|silver', re.I), 'xxxx'),
    (re.compile(r'xx|design|studio', re.I), 'xxxx'),
]
for fn in ['siteA_records.jsonl']:
    p = D(fn)
    if not os.path.exists(p):
        continue
    for line in open(p, encoding='utf-8'):
        try:
            x = json.loads(line)
        except Exception:
            continue
        name = x.get('name', '')
        cat = 'xxxx'
        for pat, c in HF_CAT:
            if pat.search(name):
                cat = c
                break
        raw.append({'en': name, 'phone': x.get('phone'), 'url': x.get('url', ''),
                    'src': 'SiteA RG xxxx', 'cat': cat, 'addr': (x.get('street', '') + ' ' + x.get('city', '')).strip(),
                    'email': ';'.join(x.get('emails', []) or [])})

#
for fn in ['harvest_v4_records.json', 'jewelry_records.json', 'exhibitions_records.json',
           'harvest_v5_records.json', 'harvest_v6_records.json',
           'harvest_v7_records.json', 'harvest_v8_records.json', 'harvest_v10_records.json']:
    p = D(fn)
    if not os.path.exists(p):
        continue
    for x in json.load(open(p, encoding='utf-8')):
        en = x.get('name') or (str(x.get('company_en', '')) + ' ' + str(x.get('company_zh', ''))).strip()
        raw.append({'en': en, 'phone': phone8(x.get('phone')), 'url': x.get('source_url', ''),
                    'src': x.get('source', ''), 'cat': x.get('category', ''), 'addr': x.get('address', '')})

print(f'xxxx {len(raw)}')

# ---------- xx + xx ----------
records = []
seen_phone, seen_company = set(), set()
stats = Counter()
for x in raw:
    en = clean_name(x['en'])
    zh = ''
    phone = phone8(x['phone'])
    url = (x['url'] or '').strip()
#
    zh_m = re.findall(r'[\u4e00-\u9fff][\u4e00-\u9fff0-9()（）·&\s]{1,40}', en)
    zh = max(zh_m, key=len).strip() if zh_m else ''
    en_only = re.sub(r'[\u4e00-\u9fff()（）·]', ' ', en)
    en_only = re.sub(r'\s+', ' ', en_only).strip()

    if not en or not valid(phone):
        stats['bad_phone'] += 1; continue
    if BANNED.search(url):
        stats['gov_or_banned'] += 1; continue
    if not url:
        stats['empty_url'] += 1; continue
    if excluded(en_only, zh):
        stats['excluded_industry'] += 1; continue
    if GIANT.search(en_only):
        stats['giant'] += 1; continue
    if FINANCE_STRICT.search(en):
        stats['finance'] += 1; continue
    if PURE_CONSULT.search(en_only) and not CONSULT_KEEP.search(en):
        stats['consult'] += 1; continue
    if DIRTY_NAME.search(en_only) or DIRTY_NAME.search(zh):
        stats['dirty'] += 1; continue
    if phone in seen_phone or key(en_only, zh) in seen_company:
        stats['dup'] += 1; continue
    seen_phone.add(phone); seen_company.add(key(en_only, zh))
    num_type = 'xx' if phone[0] in '569' else 'xx'
    records.append({'companyxx': en, 'phone': f'+852 {phone[:4]} {phone[4:]}', 'numberxx': num_type,
                    'email': x.get('email', ''), 'datasource': x['src'], 'xsourcexx': url, 'xx': x['cat'] or 'xx',
                    '_rawphone': phone})

print('xxxx:', dict(stats))
print('xxxxxx:', len(records))
from collections import Counter as C
print('xsourcexx:')
for k, v in C(x['datasource'] for x in records).most_common():
    print(f'  {v:5d}  {k}')

# ---------- xx ----------
json.dump(records, open(D('final_pure_assoc.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
cols = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']
with open(D('rg_contacts_pure.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader()
    for x in records: w.writerow({k: x.get(k, '') for k in cols})
wb = Workbook(); ws = wb.active; ws.title = 'the regionenterprisecontact'; ws.append(cols)
hf = PatternFill('solid', fgColor='1F4E78'); hfont = Font(color='FFFFFF', bold=True)
for c in range(1, len(cols) + 1):
    cell = ws.cell(row=1, column=c); cell.fill = hf; cell.font = hfont
    cell.alignment = Alignment(horizontal='center', vertical='center')
for x in records: ws.append([x.get(k, '') for k in cols])
for i, w in enumerate([55, 18, 10, 20, 32, 60, 14], 1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = 'A2'; wb.save(D('rg_contacts_pure.xlsx'))
print('xx rg_contacts_pure.xlsx/csv')
