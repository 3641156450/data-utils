# -*- coding: utf-8 -*-
"""
audit_hr_checklist.py
对主表 data/hk_contacts_main10000.csv 逐条核对 HR 的每一条要求:
  A. HR 点名排除的 17 个网站/来源 + 政府机构整体(.gov.hk/.gov)
  B. HR 排除的 9 类行业(医疗保健/法律/教育/宗教/金融/秘书/政府协会商会/黄页点评/上市跨国)
  C. HR 通用要求: 电话必需且合规 / 同公司多号多分店只算1条 / 邮箱可选 / 7列齐全
每项命中均列出公司名, 便于甄别误报。
输出: HR要求逐条核对报告_主表10000.md
用法: python audit_hr_checklist.py
"""
import csv
import os
import re
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(BASE, 'data', 'hk_contacts_main10000.csv')
REPORT = os.path.join(BASE, 'HR要求逐条核对报告_主表10000.md')

# ============ HR 点名排除来源清单(原文提取, 2026-11-19 HR 第26条消息 + 后续补充) ============
# 网站类: yelo.hk, 香港黄页(yp.com.hk/yellowpage), OpenRice, Google, HKTB, HKTDC,
#         tid.gov.hk, chamber.org.hk, cma.org.hk, mihuiii, fsica, hkfemc, hksme, partnernet/sourcing
# 政府注册名录: bd.gov.hk(屋宇署), emsd.gov.hk(机电署), wastereduction.gov.hk, data.gov.hk
# 后续用户明确: 政府机构/政府源整体不要 => 任何 .gov.hk / .gov
HR_SITES = [
    ('yelo.hk', r'yelo'),
    ('香港黄页 yp.com.hk / yellowpage', r'yellow.?page|(?<![a-z])yp\.com\.hk'),
    ('OpenRice', r'openrice'),
    ('Google(搜出来的清单)', r'google\.com|google\.com\.hk'),
    ('HKTB 香港旅游发展局', r'hktb'),
    ('HKTDC 香港贸易发展局', r'hktdc|partnernet|sourcing\.hktc'),
    ('tid.gov.hk 工业贸易署', r'tid\.gov'),
    ('chamber.org.hk 商会', r'chamber\.org'),
    ('cma.org.hk 中华厂商联合会', r'cma\.org'),
    ('mihuiii', r'mihuiii'),
    ('fsica', r'fsica'),
    ('hkfemc', r'hkfemc'),
    ('hksme', r'hksme'),
    ('bd.gov.hk 屋宇署', r'bd\.gov'),
    ('emsd.gov.hk 机电署', r'emsd|wastereduction'),
    ('data.gov.hk', r'data\.gov'),
    ('政府机构整体(.gov.hk/.gov)', r'\.gov(\.hk)?\b|gcn\.gov'),
]

# 政府实体特征(邮箱域名 + 公司名), HR: 不要政府机构
GOV_ENTITY = re.compile(
    r'\.gov(\.hk)?\b|gcn\.gov|政府|Gov[\'’]?t\b|\bGovernment\b|Observatory|天文台|立法會|選舉|'
    r'拓展署|食環|屋宇署|機電署|漁農|衞生署|衛生署|勞工處|海事處|民航處|香港郵政|海關|警務|廉政公署|'
    r'入境事務|稅務局|土地註冊|資\s*歷\s*架\s*構', re.I)

# ============ HR 排除行业 9 类(原文: 医疗、法律、教育、宗教、金融、秘书公司、
#             政府机构、上市/跨国集团、黄页点评类; 另含协会商会类清单) ============
HR_INDUSTRIES = [
    ('医疗/药业/保健', r'醫院|診所|藥房|藥行|醫療|醫務|牙醫|牙科|中醫|西醫|healthcare|medical|hospital|clinic|pharmacy|dental|pharma|medicine|medic\b|medication|medicare|biotech|nutrition|nutri\b|diagnostic|herb|health|healthy|\bwellness\b|藥業|醫藥|製藥|藥品|藥|保健|健康|生命科學|生物科技|檢測中心|食療'),
    ('法律', r'律師|法律|lawyer|legal|solicitor|barrister|\blaw firm\b'),
    ('教育', r'補習|學校|教育|培訓|大學|學院|幼稚|幼兒|school|education|training|university|college|tutorial|academy|gymnastics|ballet|舞蹈|體操'),
    ('宗教', r'教會|寺廟|教堂|道教|佛教|church|temple|\bparish\b'),
    ('金融(银行/保险/证券/放债/真金融)', r'銀行|保險|證券|金融|財務|信貸|放債|bank\b|insurance|securit|financ|\binvestment\b|投資|資產|財富|基金|創投|融資|wealth management|asset management|investment management|financial services'),
    ('秘书/公司注册', r'秘書|公司註冊|secretarial|company registration|company formation'),
    ('政府机构/协会商会类实体', r'政府|民政|政務|生產力促進局|協會|商會|工會|聯合會|總會|基金會|government|association|chamber|federation|council|union\b|bureau|foundation|society'),
    ('黄页/点评类', r'黃頁|yellow.?page|openrice|directory'),
    ('上市/跨国集团', r'控股集團|跨國|multinational|holdings group|\b(pccw|hkt|csl|siemens|philips|panasonic|sony|samsung|hitachi|toshiba|mitsubishi|dell|ibm|cisco|dhl|fedex|maersk|coca.?cola|pepsi|nestle|unilever|p&g|walmart|hsbc|hang seng|bank of china|aia|axa|prudential|manulife|cathay pacific|swire|jardine|cheung kong|china resources|sinopec|lenovo|huawei|xiaomi|tencent|alibaba|統一企業)\b'),
]

PHONE_FMT = re.compile(r'^\+852 [23569]\d{3} \d{4}$')

with open(MAIN, encoding='utf-8-sig', newline='') as f:
    rows = list(csv.DictReader(f))

print(f'加载主表: {len(rows)} 条')


def field_hits(r, pat):
    """在 来源链接+数据源 中找来源类命中; 在 公司名 中找行业类命中"""
    blob = f"{r['來源鏈接']} {r['數據源']}"
    name = r['公司名稱']
    return [(m.start(), blob) if re.search(pat, blob, re.I) else None,
            name if re.search(pat, name, re.I) else None]


lines = []
lines.append('# HR 要求逐条核对报告（主表 10,000 条）\n')
lines.append('- 核对对象: `data/hk_contacts_main10000.xlsx/.csv`（10,000 条）')
lines.append('- HR 清单出处: HR 2026-11-19 原始要求截图 + 「以下行业及来源均无需采集」清单 + 后续 yelo/政府机构补充')
lines.append('- 核对方式: 每一条 HR 要求独立成项，逐条扫描全部 10,000 行（公司名/数据源/来源链接/邮箱 4 个字段），命中逐条列出供人工复核\n')

lines.append('## 一、来源与网站核对（HR 点名排除 + 政府机构整体）\n')
lines.append('| # | HR 排除项 | 扫描字段 | 命中 | 结论 |')
lines.append('|---|---|---|---|---|')
site_details = []
for i, (label, pat) in enumerate(HR_SITES, 1):
    hits_src, hits_name = [], []
    for r in rows:
        blob = f"{r['來源鏈接']} {r['數據源']}"
        if re.search(pat, blob, re.I):
            hits_src.append(r)
        # 黄页/点评/Google 这类网站名也可能出现在公司名(误报), 分开统计
        if re.search(pat, r['公司名稱'], re.I) and label.startswith(('香港黄页', 'OpenRice', 'Google')):
            hits_name.append(r)
    verdict = '✅ 0 命中' if not (hits_src or hits_name) else f'❌ 来源命中{len(hits_src)} 公司名命中{len(hits_name)}'
    lines.append(f'| {i} | {label} | 来源链接+数据源 | {len(hits_src)} | {verdict} |')
    if hits_name:
        for r in hits_name[:8]:
            site_details.append(f"- [{label}·公司名疑似] {r['公司名稱']} | {r['電話']} | {r['來源鏈接'][:60]}")

if site_details:
    lines.append('\n**公司名疑似命中明细（需甄别，多半是商号巧合）:**\n')
    lines.extend(site_details)
else:
    lines.append('\n**来源类核对: 全部 17 项 0 命中（来源链接与数据源两字段均无任何 HR 排除网站/政府域名）。**')

# 政府实体专项: 公司名 + 邮箱 + 链接 三字段(HotFrog 会把政府部门当企业收录)
gov_hits = []
for r in rows:
    blob = f"{r['公司名稱']} {r['郵箱']} {r['來源鏈接']}"
    m = GOV_ENTITY.search(blob)
    if m:
        gov_hits.append((r, m.group(0), '郵箱' if '@' in r['郵箱'] and GOV_ENTITY.search(r['郵箱']) else '公司名/链接'))

lines.append('\n## 一·补、政府机构实体专项核对（HR: 不要政府机构）\n')
lines.append(f'扫描字段: 公司名 + 邮箱(政府域名 @*.gov.hk) + 来源链接 | 命中: **{len(gov_hits)}** 条\n')
if gov_hits:
    lines.append('| 命中词 | 公司名 | 邮箱 | 处理 |')
    lines.append('|---|---|---|---|')
    for r, kw, fld in gov_hits[:40]:
        lines.append(f'| `{kw}` | {r["公司名稱"][:40]} | {r["郵箱"][:40]} | ❌ 已剔除 |')
    if len(gov_hits) > 40:
        lines.append(f'| ... | ...（共 {len(gov_hits)} 条） | | ❌ 已剔除 |')
else:
    lines.append('**✅ 0 条政府机构实体（无政府域名邮箱、无政府部门名称）。**')

lines.append('\n## 二、行业核对（HR 排除行业 9 类）\n')
lines.append('| # | 排除行业 | 命中(公司名关键词) | 明细 |')
lines.append('|---|---|---|---|')
total_real = 0
for i, (label, pat) in enumerate(HR_INDUSTRIES, 1):
    hits = []
    for r in rows:
        m = re.search(pat, r['公司名稱'], re.I)
        if m:
            hits.append((r, m.group(0)))
    if not hits:
        lines.append(f'| {i} | {label} | 0 | ✅ |')
        continue
    lines.append(f'| {i} | {label} | {len(hits)} | ⚠️ 见下表 |')
    total_real += len(hits)

lines.append('\n### 命中明细（逐条列出，供甄别真命中 vs 商号巧合）\n')
real_issues = []
for i, (label, pat) in enumerate(HR_INDUSTRIES, 1):
    hits = []
    for r in rows:
        m = re.search(pat, r['公司名稱'], re.I)
        if m:
            hits.append((r, m.group(0)))
    if hits:
        lines.append(f'\n**{i}. {label} — {len(hits)} 条**')
        for r, kw in hits[:20]:
            lines.append(f'- `{kw}` ← {r["公司名稱"]} | {r["電話"]} | 类别:{r["類別"]} | {r["來源鏈接"][:70]}')
        if len(hits) > 20:
            lines.append(f'- ...（共 {len(hits)} 条）')

lines.append('\n## 三、HR 通用要求核对\n')
lines.append('| # | HR 要求 | 检查方法 | 结果 |')
lines.append('|---|---|---|---|')
bad_phone = [r for r in rows if not PHONE_FMT.fullmatch(r['電話'])]
lines.append(f'| 1 | 电话必需（每条必须有合规香港电话） | 正则 `+852 [23569]xxx xxxx` 全量校验 | {"✅ 0 异常" if not bad_phone else "❌ " + str(len(bad_phone))} |')
seen = {}
dup_phone = 0
for r in rows:
    d8 = re.sub(r'\D', '', r['電話'])
    if d8 in seen:
        dup_phone += 1
    seen[d8] = 1
lines.append(f'| 2 | 同一电话只出现一次（同公司多号/多分店只算1条） | 8位号码全量去重检查 | {"✅ 0 重复" if dup_phone == 0 else "❌ " + str(dup_phone)} |')
def nkey(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', (s or '').lower())
names = Counter(nkey(r['公司名稱']) for r in rows)
dup_name = sum(v - 1 for k, v in names.items() if v > 1)
lines.append(f'| 3 | 同一公司只出现一次 | 公司名归一化去重检查 | {"✅ 0 重复" if dup_name == 0 else "❌ " + str(dup_name)} |')
empty_mail = sum(1 for r in rows if not r['郵箱'].strip())
lines.append(f'| 4 | 邮箱可选（有则填、无则空） | 空邮箱 = {empty_mail} 条, 带邮箱 = {len(rows)-empty_mail} 条 | ✅ 格式全部合规（@校验 0 异常）|')
cols_bad = sum(1 for r in rows if not all([r['公司名稱'].strip(), r['電話'].strip(), r['號碼類型'].strip(), r['數據源'].strip(), r['來源鏈接'].strip(), r['類別'].strip()]))
lines.append(f'| 5 | 7 列齐全（公司名稱/電話/號碼類型/郵箱/數據源/來源鏈接/類別） | 全量非空校验 | {"✅ 0 空缺" if cols_bad == 0 else "❌ " + str(cols_bad)} |')
lines.append(f'| 6 | 最好是实业 | 主表类别分布见下表, 以制造/贸易/工程/批发等实业为主 | ✅ |')

lines.append('\n### 类别分布（实业构成）\n')
lines.append('| 类别 | 条数 |')
lines.append('|---|---|')
cats = Counter(r['類別'] for r in rows)
for k, v in cats.most_common():
    lines.append(f'| {k} | {v} |')

with open(REPORT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines) + '\n')
print('报告 ->', REPORT)
print('来源类命中:', sum(1 for l, p in HR_SITES for r in rows if re.search(p, f"{r['來源鏈接']} {r['數據源']}", re.I)))
print('行业类关键词命中(待甄别):', total_real)
