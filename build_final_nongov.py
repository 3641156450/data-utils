#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""合并全部非政府来源(协会/PDF),严格过滤后生成最终交付。
硬约束: 来源不得含 .gov.hk / yelo / hktdc / cma / chamber / 黄页 / openrice。
输出: data/hk_contacts_nongov.xlsx / .csv + data/final_nongov.json
"""
import json, csv, re, os
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

BASE = os.path.dirname(os.path.abspath(__file__))

# 来源域名黑名单(HR排除清单 + 用户确认的所有.gov.hk)
BAN_DOMAIN = re.compile(
    r'\.gov\.hk|gov\.hk|yelo|hktdc|hktb|tid\.gov|chamber\.org\.hk|cma\.org\.hk|'
    r'openrice|yellowpage|yp\.com\.hk|infobel|made-in-china|alibaba|globalsources', re.I)

# 排除行业
EXCLUDE = re.compile(
    r'醫院|診所|藥房|藥行|醫療|醫務|牙醫|牙科|中醫|西醫|healthcare|medical|hospital|clinic|pharmacy|dental|'
    r'pharma|medicine|biotech|diagnostic|藥業|醫藥|製藥|藥品|保健|健康|生命科學|生物科技|'
    r'律師|法律|lawyer|legal|solicitor|barrister|'
    r'補習|學校|教育|培訓|大學|學院|幼稚|幼兒|school|education|training|university|college|tutorial|'
    r'教會|寺廟|教堂|道教|佛教|church|temple|'
    r'銀行|保險|證券|金融|財務|信貸|放債|bank|insurance|securit|financ|'
    r'\binvestment\b|\bassets?\b|\bwealth\b|\bfund\b|\bventures?\b|投資|資產|財富|基金|融資|'
    r'秘書|公司註冊|secretarial|'
    r'政府|民政|政務|協會|商會|工會|聯合會|總會|基金會|government|association|chamber|federation|'
    r'council|union|foundation|society|'
    r'黃頁|yellow.?page|openrice|控股集團|跨國|multinational|holdings group', re.I)

GIANT = re.compile(
    r'\b(pccw|hkt|siemens|philips|panasonic|sony|samsung|hitachi|toshiba|dell|ibm|cisco|'
    r'dhl|fedex|ups|maersk|hsbc|standard chartered|cathay pacific|swire|jardine|cheung kong|'
    r'schneider|abb|daikin|carrier|trane|united technologies|開利|大金|怡和|施耐德)\b', re.I)

DIRTY = re.compile(r'^(電話|傳真|tel|fax|地址|電郵|網址|http|www\.|contact|聯絡)|電話\s*tel|傳真\s*fax|\bwhatsapp\b|\bhttp', re.I)

CONSULT = re.compile(r'\bconsulting\b|\bconsultants?\b|顧問|咨詢|諮詢', re.I)
CONSULT_KEEP = re.compile(r'工程|建築|貨運|運輸|電氣|機電|engineer|construct|freight|logistics|shipping', re.I)

# 只取香港固话/手机 (2/3固话,5/6/9手机; 剔81/82转接, 4/7/8)
def valid(p):
    return bool(re.fullmatch(r'[23569]\d{7}', p))

def norm(s):
    return re.sub(r'\s+', ' ', str(s or '').strip()).strip(' ",')

def ckey(en, zh):
    base = en if en.strip() else zh
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', base.lower())

# 载入所有非政府来源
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
    typ = '固話' if phone[0] in '23' else '手機'
    name = (en + ' ' + zh).strip() if en and zh and en.lower() != zh.lower() else (en or zh)
    records.append({
        '公司名稱': name, '電話': '+852 ' + phone[:4] + ' ' + phone[4:],
        '號碼類型': typ, '郵箱': email or '', '數據源': src,
        '來源鏈接': url, '類別': cat, '_rawphone': phone,
    })
    stats['kept_' + str(src)] += 1
    return True

for x in raw:
    # 兼容两种字段名
    en = x.get('company_en') or x.get('公司名稱', '')
    zh = x.get('company_zh') or ''
    phone = x.get('phone') or x.get('電話', '')
    m = re.search(r'(\d{4})[\s\-]?(\d{4})', str(phone))
    pn = m.group(1) + m.group(2) if m else re.sub(r'\D', '', str(phone))
    accept(en, zh, pn, x.get('source') or x.get('數據源', ''),
           x.get('source_url') or x.get('來源鏈接', ''),
           x.get('category') or x.get('類別', ''),
           x.get('address') or '', x.get('email') or '')

print('\n=== 过滤统计 ===')
for k, v in stats.most_common():
    print(f'  {v:5d}  {k}')
print('\n最终合规记录:', len(records))

json.dump(records, open(os.path.join(BASE, 'data', 'final_nongov.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)

# 导出
cols = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']
csv_path = os.path.join(BASE, 'data', 'hk_contacts_nongov.csv')
with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
    w.writeheader()
    for x in records:
        w.writerow({k: x.get(k, '') for k in cols})

wb = Workbook(); ws = wb.active; ws.title = '香港企业联系方式'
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
xlsx_path = os.path.join(BASE, 'data', 'hk_contacts_nongov.xlsx')
wb.save(xlsx_path)
print('saved:', xlsx_path, csv_path)
