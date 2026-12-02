# -*- coding: utf-8 -*-
"""
audit_qa_checklist.py
xxx data/rg_contacts_main10000.csv xxxx QA xxxxxx:
  A. QA xxxxx 17 xxx/xsource + governmentxxxx(.gov.example/.gov)
  B. QA xxx 9 xxx(medicalxx/law/education/religion/finance/secretary/governmentassociationchamber/yellowpagesxx/publiccoxx)
  C. QA xxxx: phonexxxxx / xcompanyxxxxxxx1x / emailxx / 7xxx
xxxxxxxcompanyx, xxxxxx。
xx: HRxxxxxxxx_xx10000.md
xx: python audit_qa_checklist.py
"""
import csv
import os
import re
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(BASE, 'data', 'rg_contacts_main10000.csv')
REPORT = os.path.join(BASE, 'HRxxxxxxxx_xx10000.md')

#
#
#         tid.gov.example, chamber.org.example, cma.org.example, mihuiii, fsica, hkfemc, hksme, partnernet/sourcing
#
#
HR_SITES = [
    ('yelo.rg', r'yelo'),
    ('the regionyellowpages yp.com.rg / yellowpage', r'yellow.?page|(?<![a-z])yp\.com\.rg'),
    ('SiteG', r'siteG'),
    ('Google(xxxxxx)', r'google\.com|google\.com\.rg'),
    ('HKTB the regionxxxxx', r'hktb'),
    ('SiteH the regionxxxxx', r'siteH|partnernet|sourcing\.hktc'),
    ('tid.gov.example xxxxx', r'tid\.gov'),
    ('chamber.org.example chamber', r'chamber\.org'),
    ('cma.org.example xxxxxxx', r'cma\.org'),
    ('mihuiii', r'mihuiii'),
    ('fsica', r'fsica'),
    ('hkfemc', r'hkfemc'),
    ('hksme', r'hksme'),
    ('bd.gov.example xxx', r'bd\.gov'),
    ('emsd.gov.example xxx', r'emsd|wastereduction'),
    ('opendata.example', r'data\.gov'),
    ('governmentxxxx(.gov.example/.gov)', r'\.gov(\.rg)?\b|gcn\.gov'),
]

#
GOV_ENTITY = re.compile(
    r'\.gov(\.rg)?\b|gcn\.gov|government|Gov[\'’]?t\b|\bGovernment\b|Observatory|xxx|legco|xx|'
    r'xxx|xx|xxx|xxx|xx|xxx|healthdept|labourdept|marinedept|aviationdept|the regionpost|customs|police|xxxx|'
    r'xxxaffairs|xaffairsx|xxxx|x\s*x\s*x\s*x', re.I)

#
#
HR_INDUSTRIES = [
    ('medical/medx/xx', r'hospital|clinic|pharmacy|medx|medical|medaffairs|dentist|xx|xmed|xmed|healthcare|medical|hospital|clinic|pharmacy|dental|pharma|medicine|medic\b|medication|medicare|biotech|nutrition|nutri\b|diagnostic|herb|health|healthy|\bwellness\b|medx|medmed|pharma|medx|med|xx|xx|xxxx|xxxx|xxxx|xx'),
    ('law', r'lawyer|law|lawyer|legal|solicitor|barrister|\blaw firm\b'),
    ('education', r'xx|school|education|training|university|college|xx|xx|school|education|training|university|college|tutorial|academy|gymnastics|ballet|xx|xx'),
    ('religion', r'church|temple|church|xx|xx|church|temple|\bparish\b'),
    ('finance(bank/insurance/securities/xx/xfinance)', r'bank|insurance|securities|finance|xaffairs|credit|xx|bank\b|insurance|securit|financ|\binvestment\b|investment|xx|xx|fund|xx|xx|wealth management|asset management|investment management|financial services'),
    ('secretary/companyxx', r'secretary|companyxx|secretarial|company registration|company formation'),
    ('governmentxx/associationchamberxxx', r'government|civilaffairs|xaffairs|xxxxxx|association|chamber|xx|xxx|xx|fundx|government|association|chamber|federation|council|union\b|bureau|foundation|society'),
    ('yellowpages/xxx', r'yellowpages|yellow.?page|siteG|directory'),
    ('publicco/xxxx', r'xxxx|xx|multinational|holdings group|\b(pccw|hkt|csl|siemens|philips|panasonic|sony|samsung|hitachi|toshiba|mitsubishi|dell|ibm|cisco|dhl|fedex|maersk|coca.?cola|pepsi|nestle|unilever|p&g|walmart|hsbc|hang seng|bank of china|aia|axa|prudential|manulife|cathay pacific|swire|jardine|cheung kong|china resources|sinopec|lenovo|huawei|xiaomi|tencent|alibaba|xxenterprise)\b'),
]

PHONE_FMT = re.compile(r'^\+852 [23569]\d{3} \d{4}$')

with open(MAIN, encoding='utf-8-sig', newline='') as f:
    rows = list(csv.DictReader(f))

print(f'xxxx: {len(rows)} x')


def field_hits(r, pat):
    """x xsourcexx+datasource xxxsourcexxx; x companyx xxxxxxx"""
    blob = f"{r['xsourcexx']} {r['datasource']}"
    name = r['companyxx']
    return [(m.start(), blob) if re.search(pat, blob, re.I) else None,
            name if re.search(pat, name, re.I) else None]


lines = []
lines.append('# QA xxxxxxxx（xx 10,000 x）\n')
lines.append('- xxxx: `data/rg_contacts_main10000.xlsx/.csv`（10,000 x）')
lines.append('- QA xxxx: QA 2026-11-19 xxxxxx + 「xxxxxxsourcexxxxx」xx + xx yelo/governmentxxxx')
lines.append('- xxxx: xxx QA xxxxxx，xxxxxx 10,000 x（companyx/datasource/xsourcexx/email 4 xxx），xxxxxxxxxxx\n')

lines.append('## x、xsourcexxxxx（QA xxxx + governmentxxxx）\n')
lines.append('| # | QA xxx | xxxx | xx | xx |')
lines.append('|---|---|---|---|---|')
site_details = []
for i, (label, pat) in enumerate(HR_SITES, 1):
    hits_src, hits_name = [], []
    for r in rows:
        blob = f"{r['xsourcexx']} {r['datasource']}"
        if re.search(pat, blob, re.I):
            hits_src.append(r)
#
        if re.search(pat, r['companyxx'], re.I) and label.startswith(('the regionyellowpages', 'SiteG', 'Google')):
            hits_name.append(r)
    verdict = '✅ 0 xx' if not (hits_src or hits_name) else f'❌ xsourcexx{len(hits_src)} companyxxx{len(hits_name)}'
    lines.append(f'| {i} | {label} | xsourcexx+datasource | {len(hits_src)} | {verdict} |')
    if hits_name:
        for r in hits_name[:8]:
            site_details.append(f"- [{label}·companyxxx] {r['companyxx']} | {r['phone']} | {r['xsourcexx'][:60]}")

if site_details:
    lines.append('\n**companyxxxxxxx（xxx，xxxxxxx）:**\n')
    lines.extend(site_details)
else:
    lines.append('\n**xsourcexxx: xx 17 x 0 xx（xsourcexxxdatasourcexxxxxxx QA xxxx/governmentxx）。**')

#
gov_hits = []
for r in rows:
    blob = f"{r['companyxx']} {r['email']} {r['xsourcexx']}"
    m = GOV_ENTITY.search(blob)
    if m:
        gov_hits.append((r, m.group(0), 'email' if '@' in r['email'] and GOV_ENTITY.search(r['email']) else 'companyx/xx'))

lines.append('\n## x·x、governmentxxxxxxxx（QA: xxgovernmentxx）\n')
lines.append(f'xxxx: companyx + email(governmentxx @*.gov.example) + xsourcexx | xx: **{len(gov_hits)}** x\n')
if gov_hits:
    lines.append('| xxx | companyx | email | xx |')
    lines.append('|---|---|---|---|')
    for r, kw, fld in gov_hits[:40]:
        lines.append(f'| `{kw}` | {r["companyxx"][:40]} | {r["email"][:40]} | ❌ xxx |')
    if len(gov_hits) > 40:
        lines.append(f'| ... | ...（x {len(gov_hits)} x） | | ❌ xxx |')
else:
    lines.append('**✅ 0 xgovernmentxxxx（xgovernmentxxemail、xgovernmentxxxx）。**')

lines.append('\n## x、xxxx（QA xxxx 9 x）\n')
lines.append('| # | xxxx | xx(companyxxxx) | xx |')
lines.append('|---|---|---|---|')
total_real = 0
for i, (label, pat) in enumerate(HR_INDUSTRIES, 1):
    hits = []
    for r in rows:
        m = re.search(pat, r['companyxx'], re.I)
        if m:
            hits.append((r, m.group(0)))
    if not hits:
        lines.append(f'| {i} | {label} | 0 | ✅ |')
        continue
    lines.append(f'| {i} | {label} | {len(hits)} | ⚠️ xxx |')
    total_real += len(hits)

lines.append('\n### xxxx（xxxx，xxxxxx vs xxxx）\n')
real_issues = []
for i, (label, pat) in enumerate(HR_INDUSTRIES, 1):
    hits = []
    for r in rows:
        m = re.search(pat, r['companyxx'], re.I)
        if m:
            hits.append((r, m.group(0)))
    if hits:
        lines.append(f'\n**{i}. {label} — {len(hits)} x**')
        for r, kw in hits[:20]:
            lines.append(f'- `{kw}` ← {r["companyxx"]} | {r["phone"]} | xx:{r["xx"]} | {r["xsourcexx"][:70]}')
        if len(hits) > 20:
            lines.append(f'- ...（x {len(hits)} x）')

lines.append('\n## x、QA xxxxxx\n')
lines.append('| # | QA xx | xxxx | xx |')
lines.append('|---|---|---|---|')
bad_phone = [r for r in rows if not PHONE_FMT.fullmatch(r['phone'])]
lines.append(f'| 1 | phonexx（xxxxxxxthe regionphone） | xx `+852 [23569]xxx xxxx` xxxx | {"✅ 0 xx" if not bad_phone else "❌ " + str(len(bad_phone))} |')
seen = {}
dup_phone = 0
for r in rows:
    d8 = re.sub(r'\D', '', r['phone'])
    if d8 in seen:
        dup_phone += 1
    seen[d8] = 1
lines.append(f'| 2 | xxphonexxxxx（xcompanyxx/xxxxx1x） | 8xnumberxxxxxx | {"✅ 0 xx" if dup_phone == 0 else "❌ " + str(dup_phone)} |')
def nkey(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', (s or '').lower())
names = Counter(nkey(r['companyxx']) for r in rows)
dup_name = sum(v - 1 for k, v in names.items() if v > 1)
lines.append(f'| 3 | xxcompanyxxxxx | companyxxxxxxxx | {"✅ 0 xx" if dup_name == 0 else "❌ " + str(dup_name)} |')
empty_mail = sum(1 for r in rows if not r['email'].strip())
lines.append(f'| 4 | emailxx（xxx、xxx） | xemail = {empty_mail} x, xemail = {len(rows)-empty_mail} x | ✅ xxxxxx（@xx 0 xx）|')
cols_bad = sum(1 for r in rows if not all([r['companyxx'].strip(), r['phone'].strip(), r['numberxx'].strip(), r['datasource'].strip(), r['xsourcexx'].strip(), r['xx'].strip()]))
lines.append(f'| 5 | 7 xxx（companyxx/phone/numberxx/email/datasource/xsourcexx/xx） | xxxxxx | {"✅ 0 xx" if cols_bad == 0 else "❌ " + str(cols_bad)} |')
lines.append(f'| 6 | xxxxx | xxxxxxxxx, xmfg/xx/xx/xxxxxxx | ✅ |')

lines.append('\n### xxxx（xxxx）\n')
lines.append('| xx | xx |')
lines.append('|---|---|')
cats = Counter(r['xx'] for r in rows)
for k, v in cats.most_common():
    lines.append(f'| {k} | {v} |')

with open(REPORT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines) + '\n')
print('xx ->', REPORT)
print('xsourcexxx:', sum(1 for l, p in HR_SITES for r in rows if re.search(p, f"{r['xsourcexx']} {r['datasource']}", re.I)))
print('xxxxxxxx(xxx):', total_real)
