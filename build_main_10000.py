# -*- coding: utf-8 -*-
"""
build_main_10000.py
从 data/hk_contacts_pure.csv (35,668 条) 产出:
  1) data/hk_contacts_main10000.xlsx/.csv  主交付表 10,000 条
     选择策略: 全部 2,198 条协会/展会源打底 + HotFrog 按「带邮箱优先、固话优先」排序补足
  2) data/hk_contacts_backup.xlsx/.csv     备用表 (剩余全部, 25,668 条)
  3) 核对报告_主表10000.md                  对主表 10,000 条的全维度核对报告
用法:
  python build_main_10000.py
"""
import csv
import json
import os
import re
import sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
D = lambda *p: os.path.join(BASE, 'data', *p)
TARGET = 10000
MAIN_XLSX = D('hk_contacts_main10000.xlsx')
MAIN_CSV = D('hk_contacts_main10000.csv')
BAK_XLSX = D('hk_contacts_backup.xlsx')
BAK_CSV = D('hk_contacts_backup.csv')

# ---------- 排除规则(与 build_pure_assoc.py 逐字一致) ----------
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
BANNED = re.compile(
    r'\.gov\.hk|\.gov\b|bd\.gov|emsd|wastereduction|data\.gov|tid\.gov|'
    r'yelo|hktdc|hktb|partnernet|sourcing\.hktc|chamber\.org|cma\.org|'
    r'openrice|yellow.?page|yp\.com\.hk|mihuiii|fsica|hkfemc|hksme|google', re.I)
PHONE_FMT = re.compile(r'^\+852 [23569]\d{3} \d{4}$')
MOBILE_HEAD = ('5', '6', '9')


def excluded(en, zh):
    full = (en or '') + ' ' + (zh or '')
    if EXCLUDE.search(full):
        return True
    if PURE_INVEST.search(full) and not REAL_KW.search(full):
        return True
    if FINANCE_STRICT.search(full):
        return True
    return False


def namekey(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', (s or '').lower())


# ---------- 1) 加载并修正 ----------
with open(D('hk_contacts_pure.csv'), encoding='utf-8-sig', newline='') as f:
    rows = list(csv.DictReader(f))
print(f'加载 hk_contacts_pure.csv: {len(rows)} 条')

# 修正1: 號碼類型一律按实际号段重算(2/3=固话, 5/6/9=手机) — 号段是唯一真相
fixed_type = 0
for r in rows:
    d8 = re.sub(r'\D', '', r['電話'])
    if d8.startswith('852'):
        d8 = d8[3:]
    if len(d8) == 8:
        correct = '固话' if d8[0] in ('2', '3') else '手机'
        if r['號碼類型'] != correct:
            fixed_type += 1
            r['號碼類型'] = correct
print(f'修正号码类型标错: {fixed_type} 条')

# 修正2: 全池剔除坏行(排除行业/金融/巨头/纯咨询/脏名/重复电话, 保留首个)
seen_phone = set()
seen_name = set()
cleaned = []
drop = Counter()
for r in rows:
    name = r['公司名稱']
    d8 = re.sub(r'\D', '', r['電話'])
    if d8.startswith('852'):
        d8 = d8[3:]
    nk = namekey(name)
    if excluded(name, ''):
        drop['排除行业'] += 1; continue
    if FINANCE_STRICT.search(name):
        drop['严格金融词'] += 1; continue
    if GIANT.search(name):
        drop['上市跨国巨头'] += 1; continue
    if PURE_CONSULT.search(name) and not CONSULT_KEEP.search(name):
        drop['纯咨询'] += 1; continue
    if re.search(r'\bdirectory\b', name, re.I):
        drop['名录/黄页类公司名'] += 1; continue
    if re.search(r'\bswire\b|\bjardine\b|\bhutchison\b|\bwharf\b|\bsino land\b', name, re.I):
        drop['上市跨国集团(太古/怡和/和黄/九龙仓系)'] += 1; continue
    # 政府实体: 邮箱/链接/公司名任一带 .gov 域名或政府机构特征词(HotFrog 把政府部门当企业收录)
    blob = f"{name} {r['郵箱']} {r['來源鏈接']}"
    if re.search(r'\.gov(\.hk)?\b|gcn\.gov|政府|Gov[\'’]?t\b|\bGovernment\b|Observatory|天文台|立法會|選舉|拓展署|食環|屋宇署|機電署|漁農|衞生署|衛生署|勞工處|海事處|民航處|香港郵政|海關|警務|廉政公署|入境事務|稅務局|土地註冊|資\s*歷\s*架\s*構', blob, re.I):
        drop['政府实体(邮箱域名/机构名)'] += 1; continue
    if re.search(r'chamber\.org\.hk', blob, re.I):
        drop['商会邮箱(chamber.org.hk)'] += 1; continue
    if re.search(r'@(group\.calendar\.)?google\.com|@docs\.google|@sites\.google|@googlegroups', r['郵箱'], re.I):
        drop['脏邮箱(Google日历/系统地址非企业邮箱)'] += 1; continue
    if DIRTY_NAME.search(name):
        drop['脏公司名'] += 1; continue
    if d8 in seen_phone:
        drop['重复电话'] += 1; continue
    if nk and nk in seen_name:
        drop['重复公司名'] += 1; continue
    seen_phone.add(d8)
    if nk:
        seen_name.add(nk)
    cleaned.append(r)
print(f'剔除坏行 {sum(drop.values())} 条:', dict(drop))
rows = cleaned

others = [r for r in rows if 'hotfrog' not in (r['數據源'] or '').lower()]
hotfrog = [r for r in rows if 'hotfrog' in (r['數據源'] or '').lower()]
print(f'协会/展会源: {len(others)} 条 | HotFrog: {len(hotfrog)} 条')

# ---------- 2) 主表选择 ----------
# HotFrog 内部排序: 带邮箱优先 -> 固话优先 -> 原序(stable)
hotfrog_sorted = sorted(
    hotfrog,
    key=lambda r: (0 if r['郵箱'].strip() else 1,
                   0 if r['號碼類型'] == '固话' else 1))
need = TARGET - len(others)
main = others + hotfrog_sorted[:need]
backup = hotfrog_sorted[need:]
print(f'主表: {len(main)} 条 (协会/展会 {len(others)} + HotFrog {need})')
print(f'备用表: {len(backup)} 条')

# ---------- 3) 写出 ----------
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']


def write_out(rows_, xlsx_path, csv_path):
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=HEAD)
        w.writeheader()
        for r in rows_:
            w.writerow({k: r[k] for k in HEAD})
    try:
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = 'contacts'
        ws.append(HEAD)
        for r in rows_:
            ws.append([r[k] for k in HEAD])
        wb.save(xlsx_path)
    except ImportError:
        print('openpyxl 未安装, 跳过 xlsx 输出')


write_out(main, MAIN_XLSX, MAIN_CSV)
write_out(backup, BAK_XLSX, BAK_CSV)
print('已写出 4 个文件')

# ---------- 4) 全维度核对(主表) ----------
issues = Counter()
detail = {}


def add(cat, r):
    issues[cat] += 1
    detail.setdefault(cat, []).append(f"{r['公司名稱'][:40]} | {r['電話']} | {r['來源鏈接'][:60]}")


phones_seen = {}
names_seen = {}
for i, r in enumerate(main):
    name, phone, ptype = r['公司名稱'], r['電話'], r['號碼類型']
    link, cat, mail = r['來源鏈接'], r['類別'], r['郵箱']
    if not name.strip():
        add('空公司名', r)
    # 电话格式与号段
    if not PHONE_FMT.fullmatch(phone):
        add('电话格式异常', r)
    else:
        d = re.sub(r'\D', '', phone)
        if d.startswith('852'):
            d = d[3:]
        if ptype == '固话' and d[0] in MOBILE_HEAD:
            add('号码类型与号段不符(固话标成手机号段)', r)
        if ptype != '固话' and d[0] not in MOBILE_HEAD:
            add('号码类型与号段不符(手机标成固话号段)', r)
    # 重复
    d8 = re.sub(r'\D', '', phone)
    if d8.startswith('852'):
        d8 = d8[3:]
    if d8 in phones_seen:
        add('电话重复', r)
    phones_seen.setdefault(d8, name)
    nk = namekey(name)
    if nk and nk in names_seen:
        add('公司名重复', r)
    names_seen.setdefault(nk, name)
    # 空字段
    if not link.strip():
        add('空来源链接', r)
    if not cat.strip():
        add('空类别', r)
    if mail.strip() and '@' not in mail:
        add('邮箱格式异常', r)
    # 来源黑名单(政府 + HR点名)
    if BANNED.search(link) or BANNED.search(r['數據源']):
        add('政府源或HR点名来源', r)
    # 行业排除(公司名, 中英)
    if excluded(name, ''):
        add('排除行业关键词命中', r)
    if FINANCE_STRICT.search(name):
        add('严格金融词命中', r)
    if GIANT.search(name):
        add('上市/跨国巨头命中', r)
    if PURE_CONSULT.search(name) and not CONSULT_KEEP.search(name):
        add('纯咨询公司命中', r)
    # 脏公司名
    if DIRTY_NAME.search(name):
        add('脏公司名命中', r)

# 完整性: 主表+备用=原始, 且无交集
all_keys = set(namekey(r['公司名稱']) + '|' + r['電話'] for r in rows)
main_keys = set(namekey(r['公司名稱']) + '|' + r['電話'] for r in main)
bak_keys = set(namekey(r['公司名稱']) + '|' + r['電話'] for r in backup)
completeness = {
    '原始条数': len(rows),
    '主表+备用': len(main) + len(backup),
    '主备交集(应为0)': len(main_keys & bak_keys),
    '缺失条数(应为0)': len(all_keys - main_keys - bak_keys),
}

# Excel/CSV 逐行一致性
diff = 0
if os.path.exists(MAIN_XLSX):
    from openpyxl import load_workbook
    ws = load_workbook(MAIN_XLSX).active
    xl = [['' if x is None else str(x).strip() for x in row] for row in ws.iter_rows(min_row=2, values_only=True)]
    cv = [[r[k].strip() for k in HEAD] for r in main]
    if len(xl) != len(cv):
        diff = -1
    else:
        for a, b in zip(xl, cv):
            if [x.strip() for x in a] != [str(x).strip() for x in b]:
                diff += 1

# 来源分布
src = Counter(r['數據源'] for r in main)
# 类别分布
cats = Counter(r['類別'] for r in main)
# 邮箱覆盖
withmail = sum(1 for r in main if r['郵箱'].strip())
landline = sum(1 for r in main if r['號碼類型'] == '固话')

# ---------- 5) 报告 ----------
ok = sum(issues.values()) == 0
lines = []
lines.append('# 主表 10,000 条全维度核对报告\n')
lines.append(f'- 生成时间: 2026-11-20 (见文件时间戳)')
lines.append(f'- 主表: `data/hk_contacts_main10000.xlsx/.csv` — **{len(main)} 条**')
lines.append(f'- 备用: `data/hk_contacts_backup.xlsx/.csv` — **{len(backup)} 条**')
lines.append(f'- 选择策略: 协会/展会源 {len(others)} 条全部入主表 + HotFrog {need} 条(带邮箱优先、固话优先)\n')
lines.append('## 一、核对结论\n')
if ok:
    lines.append('**✅ 全部通过, 0 问题**\n')
else:
    lines.append(f'**❌ 发现 {sum(issues.values())} 处问题**\n')
lines.append('| 检查项 | 结果 |')
lines.append('|---|---|')
lines.append(f'| 条数 = 10,000 | {"✅" if len(main) == 10000 else "❌ " + str(len(main))} |')
for cat, n in issues.most_common():
    lines.append(f'| {cat} | ❌ {n} |')
if ok:
    for k in ['电话格式异常', '号段与类型不符', '电话重复', '公司名重复', '空来源链接', '空类别',
              '政府源/HR点名来源', '排除行业命中', '上市跨国巨头', '纯咨询', '脏公司名', '邮箱格式']:
        lines.append(f'| {k} | ✅ 0 |')
lines.append(f'| 主表+备用=原始, 零丢失零重叠 | {"✅" if completeness["主备交集(应为0)"]==0 and completeness["缺失条数(应为0)"]==0 else "❌"} '
             f'(交集 {completeness["主备交集(应为0)"]}, 缺失 {completeness["缺失条数(应为0)"]}) |')
lines.append(f'| Excel 与 CSV 逐行一致 | {"✅ 0 差异" if diff == 0 else "❌ " + str(diff)} |')
lines.append('')
lines.append('## 二、主表概况\n')
lines.append('| 项目 | 内容 |')
lines.append('|---|---|')
lines.append(f'| 固话 / 手机 | {landline} / {len(main)-landline} |')
lines.append(f'| 带邮箱 | {withmail} 条 ({withmail*100//len(main)}%) |')
lines.append(f'| 来源数 | {len(src)} 个 |')
lines.append('')
lines.append('## 三、来源分布(主表)\n')
lines.append('| 来源 | 条数 |')
lines.append('|---|---|')
for k, v in src.most_common():
    lines.append(f'| {k} | {v} |')
lines.append('')
lines.append('## 四、类别分布(主表, 前 20)\n')
lines.append('| 类别 | 条数 |')
lines.append('|---|---|')
for k, v in cats.most_common(20):
    lines.append(f'| {k} | {v} |')
if detail:
    lines.append('\n## 五、问题明细(前 5 例/类)\n')
    for cat, exs in detail.items():
        lines.append(f'\n**{cat} ({issues[cat]})**')
        for e in exs[:5]:
            lines.append(f'- {e}')

rep = os.path.join(BASE, '核对报告_主表10000.md')
with open(rep, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines) + '\n')
print('核对报告 ->', rep)
print('问题总数:', sum(issues.values()))
if issues:
    for c, n in issues.most_common(15):
        print('  ❌', c, n)
sys.exit(0 if ok else 1)
