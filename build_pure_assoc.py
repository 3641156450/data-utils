#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""纯非政府实业数据构建: 合并所有协会/展会名录, 硬性排除所有.gov.hk政府源。
HR明确要求不要政府机构来源, 本脚本彻底剔除任何政府域名。
输出: data/final_pure_assoc.json + data/hk_contacts_pure.xlsx/csv
"""
import json, re, os, csv
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

BASE = os.path.dirname(os.path.abspath(__file__))
D = lambda *p: os.path.join(BASE, 'data', *p)

# ---------- 排除规则(复用v3已验证版本) ----------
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
FINANCE_STRICT = re.compile(r'wealth management|asset management|investment management|financial services|融盈|創富投資|投資管理|財富管理|資產管理|投資咨詢', re.I)
DIRTY_NAME = re.compile(
    r'^(電話|傳真|tel|fax|電話號|地址|email|電郵|網址|http|www\.|\(852\)|contact|聯絡|手機|whatsapp|mobile|phone)\b|'
    r'電話\s*(telephone)?|傳真\s*(fax)?|^\(?852\)?[\s\-]*\d|\bwhatsapp\b|\bhttp|'
    r'^(Rm|Room|Suite|Unit|Floor|Flats?|Block|G/F)\b|^\d+/\d|\bBuilding\b|\bCentre\b|\bRoad\b|\bStreet\b', re.I)
# 硬性黑名单: 任何政府域名 + HR点名网站
BANNED = re.compile(
    r'\.gov\.hk|\.gov\b|bd\.gov|emsd|wastereduction|data\.gov|tid\.gov|'
    r'yelo|hktdc|hktb|partnernet|sourcing\.hktc|chamber\.org|cma\.org|'
    r'openrice|yellow.?page|yp\.com\.hk|mihuiii|fsica|hkfemc|hksme|google', re.I)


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


# ---------- 加载所有来源, 统一字段 ----------
raw = []

# 1) 旧中文格式纯协会保底(已核验)
base = json.load(open(D('pure_assoc_base.json'), encoding='utf-8'))
for x in base:
    raw.append({'en': x.get('公司名稱', ''), 'phone': x.get('_rawphone') or phone8(x.get('電話')),
                'url': x.get('來源鏈接', ''), 'src': x.get('數據源', ''), 'cat': x.get('類別', ''),
                'addr': x.get('_address', '')})

# 2) HotFrog HK 商户目录 (同行路线, 非政府、非HR点名源, JSONL 增量文件)
HF_CAT = [
    (re.compile(r'工程|建築|裝修|土木|painting|renovation|construction|contractor|engineering|builder', re.I), '建筑工程'),
    (re.compile(r'製造|廠|manufactur|factory|industrial', re.I), '制造'),
    (re.compile(r'貿易|進出口|trading|import|export|wholesale', re.I), '贸易'),
    (re.compile(r'貨運|物流|shipping|freight|logistics|courier|transport|forwarder', re.I), '物流运输'),
    (re.compile(r'印刷|print|packag|包裝', re.I), '印刷包装'),
    (re.compile(r'電子|電器|機電|electric|electronic|machin|機械|automation', re.I), '电子机电'),
    (re.compile(r'食品|餐|food|restaurant|catering|bakery', re.I), '餐饮食品'),
    (re.compile(r'成衣|製衣|紡織|garment|textile|apparel|fashion', re.I), '服装纺织'),
    (re.compile(r'珠寶|jewel|gold|silver', re.I), '珠宝首饰'),
    (re.compile(r'設計|design|studio', re.I), '设计服务'),
]
for fn in ['hotfrog_records.jsonl']:
    p = D(fn)
    if not os.path.exists(p):
        continue
    for line in open(p, encoding='utf-8'):
        try:
            x = json.loads(line)
        except Exception:
            continue
        name = x.get('name', '')
        cat = '商贸服务'
        for pat, c in HF_CAT:
            if pat.search(name):
                cat = c
                break
        raw.append({'en': name, 'phone': x.get('phone'), 'url': x.get('url', ''),
                    'src': 'HotFrog HK 商户目录', 'cat': cat, 'addr': (x.get('street', '') + ' ' + x.get('city', '')).strip(),
                    'email': ';'.join(x.get('emails', []) or [])})

# 3) 新抓英文字段源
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

print(f'原始合并 {len(raw)}')

# ---------- 过滤 + 去重 ----------
records = []
seen_phone, seen_company = set(), set()
stats = Counter()
for x in raw:
    en = clean_name(x['en'])
    zh = ''
    phone = phone8(x['phone'])
    url = (x['url'] or '').strip()
    # 拆中英文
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
    num_type = '手机' if phone[0] in '569' else '固话'
    records.append({'公司名稱': en, '電話': f'+852 {phone[:4]} {phone[4:]}', '號碼類型': num_type,
                    '郵箱': x.get('email', ''), '數據源': x['src'], '來源鏈接': url, '類別': x['cat'] or '实业',
                    '_rawphone': phone})

print('过滤统计:', dict(stats))
print('最终合规条数:', len(records))
from collections import Counter as C
print('来源分布:')
for k, v in C(x['數據源'] for x in records).most_common():
    print(f'  {v:5d}  {k}')

# ---------- 导出 ----------
json.dump(records, open(D('final_pure_assoc.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
cols = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']
with open(D('hk_contacts_pure.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader()
    for x in records: w.writerow({k: x.get(k, '') for k in cols})
wb = Workbook(); ws = wb.active; ws.title = '香港企业联系方式'; ws.append(cols)
hf = PatternFill('solid', fgColor='1F4E78'); hfont = Font(color='FFFFFF', bold=True)
for c in range(1, len(cols) + 1):
    cell = ws.cell(row=1, column=c); cell.fill = hf; cell.font = hfont
    cell.alignment = Alignment(horizontal='center', vertical='center')
for x in records: ws.append([x.get(k, '') for k in cols])
for i, w in enumerate([55, 18, 10, 20, 32, 60, 14], 1):
    ws.column_dimensions[get_column_letter(i)].width = w
ws.freeze_panes = 'A2'; wb.save(D('hk_contacts_pure.xlsx'))
print('导出 hk_contacts_pure.xlsx/csv')
