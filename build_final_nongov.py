#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xxxxxgovernmentxsource(association/PDF),xxxxxxxxxxx。
xxx: xsourcexxx .gov.example / yelo / siteH / cma / chamber / yellowpages / siteG。
xx: data/rg_contacts_nongov.xlsx / .csv + data/final_nongov.json
"""
import json, csv, re, os
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

BASE = os.path.dirname(os.path.abspath(__file__))

#
BAN_DOMAIN = re.compile(
    r'\.gov\.rg|gov\.rg|yelo|siteH|hktb|tid\.gov|chamber\.org\.rg|cma\.org\.rg|'
    r'siteG|yellowpage|yp\.com\.rg|infobel|made-in-china|alibaba|globalsources', re.I)

#
EXCLUDE = re.compile(
    r'hospital|clinic|pharmacy|medx|medical|medaffairs|dentist|xx|xmed|xmed|healthcare|medical|hospital|clinic|pharmacy|dental|'
    r'pharma|medicine|biotech|diagnostic|medx|medmed|pharma|medx|xx|xx|xxxx|xxxx|'
    r'lawyer|law|lawyer|legal|solicitor|barrister|'
    r'xx|school|education|training|university|college|xx|xx|school|education|training|university|college|tutorial|'
    r'church|temple|church|xx|xx|church|temple|'
    r'bank|insurance|securities|finance|xaffairs|credit|xx|bank|insurance|securit|financ|'
    r'\binvestment\b|\bassets?\b|\bwealth\b|\bfund\b|\bventures?\b|investment|xx|xx|fund|xx|'
    r'secretary|companyxx|secretarial|'
    r'government|civilaffairs|xaffairs|association|chamber|xx|xxx|xx|fundx|government|association|chamber|federation|'
    r'council|union|foundation|society|'
    r'yellowpages|yellow.?page|siteG|xxxx|xx|multinational|holdings group', re.I)

GIANT = re.compile(
    r'\b(pccw|hkt|siemens|philips|panasonic|sony|samsung|hitachi|toshiba|dell|ibm|cisco|'
    r'dhl|fedex|ups|maersk|hsbc|standard chartered|cathay pacific|swire|jardine|cheung kong|'
    r'schneider|abb|daikin|carrier|trane|united technologies|xx|xx|xx|xxx)\b', re.I)

DIRTY = re.compile(r'^(phone|xx|tel|fax|xx|xx|xx|http|www\.|contact|contact)|phone\s*tel|xx\s*fax|\bwhatsapp\b|\bhttp', re.I)

CONSULT = re.compile(r'\bconsulting\b|\bconsultants?\b|xx|xx|xx', re.I)
CONSULT_KEEP = re.compile(r'xx|xx|xx|xx|xx|xx|engineer|construct|freight|logistics|shipping', re.I)

#
def valid(p):
    return bool(re.fullmatch(r'[23569]\d{7}', p))

def norm(s):
    return re.sub(r'\s+', ' ', str(s or '').strip()).strip(' ",')

def ckey(en, zh):
    base = en if en.strip() else zh
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', base.lower())

#
sources = ['data/clean_assoc_base.json', 'data/new_assoc_records.json',
           'data/pdf_assoc_records.json', 'data/assoc_harvest.json']
raw = []
for f in sources:
    p = os.path.join(BASE, f)
    if os.path.exists(p):
        d = json.load(open(p, encoding='utf-8'))
        raw.extend(d)
        print('loaded', f, len(d))

records = []
seen_phone, seen_co, addr_co = set(), set(), {}
stats = Counter()

def accept(en, zh, phone, src, url, cat, addr='', email=''):
    en, zh = norm(en), norm(zh)
    if not (en or zh) or not valid(phone):
        return False
    if not url or BAN_DOMAIN.search(url):
        stats['ban_source'] += 1
        return False
    full = (en or '') + ' ' + (zh or '')
    if EXCLUDE.search(full):
        stats['exclude_industry'] += 1
        return False
    if GIANT.search(full):
        stats['giant'] += 1
        return False
    if CONSULT.search(en) and not CONSULT_KEEP.search(full):
        stats['consult'] += 1
        return False
    if DIRTY.search(en) or DIRTY.search(zh):
        stats['dirty'] += 1
        return False
    if phone in seen_phone or ckey(en, zh) in seen_co:
        stats['dup'] += 1
        return False
    ak = re.sub(r'\s+', '', addr).lower()
    ck = ckey(en, zh)
    if len(ak) > 12 and ak in addr_co:
        pv = addr_co[ak]
        if pv in ck or ck in pv or (len(ck) > 8 and len(pv) > 8 and ck[:12] == pv[:12]):
            stats['addr_dup'] += 1
            return False
    seen_phone.add(phone); seen_co.add(ck)
    if len(ak) > 12:
        addr_co[ak] = ck
    typ = 'xx' if phone[0] in '23' else 'xx'
    name = (en + ' ' + zh).strip() if en and zh and en.lower() != zh.lower() else (en or zh)
    records.append({
        'companyxx': name, 'phone': '+852 ' + phone[:4] + ' ' + phone[4:],
        'numberxx': typ, 'email': email or '', 'datasource': src,
        'xsourcexx': url, 'xx': cat, '_rawphone': phone,
    })
    stats['kept_' + str(src)] += 1
    return True

for x in raw:
#
    en = x.get('company_en') or x.get('companyxx', '')
    zh = x.get('company_zh') or ''
    phone = x.get('phone') or x.get('phone', '')
    m = re.search(r'(\d{4})[\s\-]?(\d{4})', str(phone))
    pn = m.group(1) + m.group(2) if m else re.sub(r'\D', '', str(phone))
    accept(en, zh, pn, x.get('source') or x.get('datasource', ''),
           x.get('source_url') or x.get('xsourcexx', ''),
           x.get('category') or x.get('xx', ''),
           x.get('address') or '', x.get('email') or '')

print('\n=== xxxx ===')
for k, v in stats.most_common():
    print(f'  {v:5d}  {k}')
print('\nxxxxxx:', len(records))

json.dump(records, open(os.path.join(BASE, 'data', 'final_nongov.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

#
cols = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']
csv_path = os.path.join(BASE, 'data', 'rg_contacts_nongov.csv')
with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
    w.writeheader()
    for x in records:
        w.writerow({k: x.get(k, '') for k in cols})

wb = Workbook(); ws = wb.active; ws.title = 'the regionenterprisecontact'
ws.append(cols)
for c in range(1, 8):
    ws.cell(1, c).fill = PatternFill('solid', fgColor='1F4E78')
    ws.cell(1, c).font = Font(color='FFFFFF', bold=True)
    ws.cell(1, c).alignment = Alignment(horizontal='center')
for x in records:
    ws.append([x.get(k, '') for k in cols])
for i, w in enumerate([55, 18, 10, 24, 26, 62, 16], 1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = 'A2'
xlsx_path = os.path.join(BASE, 'data', 'rg_contacts_nongov.xlsx')
wb.save(xlsx_path)
print('saved:', xlsx_path, csv_path)
