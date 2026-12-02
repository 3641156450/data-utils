#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""合并协会+政府数据,严格过滤后生成1万条干净数据。
输出: data/final_10000.json  字段同旧交付格式。
"""
import json, csv, re, os
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))

# ---------- 排除规则 ----------
# 明确排除行业(HR清单): 医疗/法律/教育/宗教/金融/秘书/政府/协会商会/上市跨国/黄页/OpenRice
EXCLUDE = re.compile(
    r'醫院|診所|藥房|藥行|醫療|醫務|牙醫|牙科|中醫|西醫|healthcare|medical|hospital|clinic|pharmacy|dental|'
    # 医药/健康/保健品(HR排除医疗) - 食品进口商名录里混入大批药业公司
    r'pharma|medicine|medic\b|biotech|nutrition|nutri\b|diagnostic|herb|'
    r'藥業|醫藥|製藥|藥品|藥|保健|健康|生命科學|生物科技|檢測中心|食療|'
    r'律師|法律|lawyer|legal|solicitor|barrister|'
    r'補習|學校|教育|培訓|大學|學院|幼稚|幼兒|school|education|training|university|college|tutorial|'
    r'教會|寺廟|教堂|道教|佛教|church|temple|'
    r'銀行|保險|證券|金融|財務|信貸|放債|bank|insurance|securit|financ|'
    # 金融投资(纯投资/资产/基金/创投, 注意保留实业商号)
    r'\binvestment\b|\bassets?\b|\bcapital\b|\bfund\b|\bventures?\b|\bwealth\b|'
    r'投資|資產|財富|基金|創投|融資|'
    r'秘書|公司註冊|secretarial|company registration|'
    r'政府|民政|政務|生產力促進局|協會|商會|工會|聯合會|總會|基金會|government|association|chamber|federation|'
    r'council|union|board|bureau|foundation|society|'
    r'黃頁|yellow.?page|openrice|'
    r'控股集團|跨國|multinational|holdings group', re.I)

# 投资类: 纯投资公司才排除,含工程/实业词保留
PURE_INVEST = re.compile(r'投資有限公司$|投資控股|國際投資|INVESTMENT(S)?\s+(CO\.?\s*)?(LTD|LIMITED)?\s*$|HOLDINGS?\s+(LTD|LIMITED)?\s*$|投資集團', re.I)
REAL_KW = re.compile(r'工程|實業|製造|貿易|電|水|機|.building|engineering|trading|manufactur|industrial|works|service|electrical|gas|food|shipping|marine|vehicle|security|construction', re.I)


def is_excluded(en, zh):
    full = (en or '') + ' ' + (zh or '')
    if EXCLUDE.search(full):
        return True
    if PURE_INVEST.search(full) and not REAL_KW.search(full):
        return True
    return False


def valid_phone(p):
    # 香港有效号码段: 固话2/3, 手机5/6/9; 剔除81/82转接段及4/7/8
    return bool(re.fullmatch(r'[23569]\d{7}', p))


def clean_name(s):
    return re.sub(r'\s+', ' ', (s or '').strip()).strip(' ",')


def company_key(en, zh):
    # 用纯英文名(大小写归一)做去重key, 避免中英文混排导致的漏判; 无英文名时用中文
    base = en if en.strip() else zh
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', base.lower())


# 大型上市/跨国集团(HR明确排除)
GIANT = re.compile(
    r'\b(pccw|hkt|hong kong telecommunications|csl|1010|china mobile|china unicom|china telecom|'
    r'siemens|philips|panasonic|sony|samsung|lg |hitachi|toshiba| Mitsubishi|dell|ibm|hp |cisco|'
    r'dhl|fedex|ups |maersk|coca.?cola|pepsi|nestle|unilever|procter|p&g|walmart|carrefour|'
    r'hsbc|standard chartered|hang seng|boc |bank of china|ai a|axa|prudential|manulife|'
    r'cathay pacific|dragonair|hk express| leasing| adel| swire|jardine|cheung kong|hbar|'
    r'china resources|crc |sinopec|petrochina|lenovo|huawei|xiaomi|tencent|alibaba|jd\.com|'
    r'schneider|newtech technology holdings|uni-president|统一企業|little sheep|小肥羊|'
    r'yum brands|nutribeyond|紐贔康)\b', re.I)

# 纯咨询公司(HR此前清洗标准: 纯管理/顾问咨询剔除, 保留工程/建筑/货运顾问)
PURE_CONSULT = re.compile(r'\bconsulting\b|\bconsultants?\b|顧問|咨詢|諮詢', re.I)
CONSULT_KEEP = re.compile(r'工程|建築|貨運|運輸|電氣|機電|engineer|construct|freight|logistics|shipping', re.I)

# 真金融(HR排除) - 更早的宽泛词表漏掉的具体金融公司
FINANCE_STRICT = re.compile(
    r'wealth management|asset management|investment management|'
    r'financial services|融盈|創富投資|投資管理|財富管理|資產管理|投資咨詢|投资谘询', re.I)

# 脏公司名: 解析残留的"電話/傳真/Tel/Fax"标签、纯号码、网址等
DIRTY_NAME = re.compile(
    r'^(電話|傳真|tel|fax|電話號|地址|email|電郵|網址|http|www\.|\(852\)|contact|聯絡|手機|whatsapp|mobile|phone)\b|'
    r'電話\s*(telephone)?|傳真\s*(fax)?|^\(?852\)?[\s\-]*\d|\bwhatsapp\b|\bhttp', re.I)


records = []
seen_phone = set()
seen_company = set()
addr_company = {}   # 地址 -> 公司名key (同地址+包含关系=同公司多号码)
stats = Counter()

def accept(en, zh, phone, source, url, category, addr='', licence=''):
    en, zh = clean_name(en), clean_name(zh)
    if not (en or zh) or not valid_phone(phone):
        return False
    # 空来源链接一律剔除(HR需可核查)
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
    # 同地址+公司名包含关系: 视为同公司不同号码,只留一条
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
    # 号码类型
    typ = '固話' if phone[0] in '23' else '手機'
    # 公司显示名: 英文名 + 中文名
    if en and zh and en.lower() != zh.lower():
        name = en + ' ' + zh
    else:
        name = en or zh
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


# 1. 优先纳入已核验的协会数据(833条)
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

# 2. 政府数据按来源分组
gov = json.load(open(os.path.join(BASE, 'data', 'gov_records.json'), encoding='utf-8'))
by_src = defaultdict(list)
for x in gov:
    by_src[x['source']].append(x)

# 来源配额比例 (目标1万, 协会已833, 剩余9167)
quota = {
    '香港机电工程署-注册电业承包商': 6100,
    '香港食安中心-注册食物进口商及分销商': 4400,
    '香港保安及护卫服务业管理局-持牌保安公司': 700,
    '香港机电工程署-注册汽车维修工场': 700,
    '香港海事处-航运名录': 350,
    '香港机电工程署-注册气体承包商': 200,
    '香港机电工程署-注册升降机承包商': 17,
}
total_target = 10000
remaining = total_target - assoc_n
# 按比例分配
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
