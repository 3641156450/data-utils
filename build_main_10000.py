# -*- coding: utf-8 -*-
"""
build_main_10000.py
x data/rg_contacts_pure.csv (35,668 x) xx:
  1) data/rg_contacts_main10000.xlsx/.csv  xxxx 10,000 x
     xxxx: xx 2,198 xassociation/xxsourcexx + SiteA x「xemailxx、xxxx」xxxx
  2) data/rg_contacts_backup.xlsx/.csv     xxx (xxxx, 25,668 x)
  3) xxxx_xx10000.md                  xxx 10,000 xxxxxxxxx
xx:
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
MAIN_XLSX = D('rg_contacts_main10000.xlsx')
MAIN_CSV = D('rg_contacts_main10000.csv')
BAK_XLSX = D('rg_contacts_backup.xlsx')
BAK_CSV = D('rg_contacts_backup.csv')

# ---------- xxxx(x build_pure_assoc.py xxxx) ----------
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
BANNED = re.compile(
    r'\.gov\.rg|\.gov\b|bd\.gov|emsd|wastereduction|data\.gov|tid\.gov|'
    r'yelo|siteH|hktb|partnernet|sourcing\.hktc|chamber\.org|cma\.org|'
    r'siteG|yellow.?page|yp\.com\.rg|mihuiii|fsica|hkfemc|hksme|google', re.I)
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


# ---------- 1) xxxxx ----------
with open(D('rg_contacts_pure.csv'), encoding='utf-8-sig', newline='') as f:
    rows = list(csv.DictReader(f))
print(f'xx rg_contacts_pure.csv: {len(rows)} x')

#
fixed_type = 0
for r in rows:
    d8 = re.sub(r'\D', '', r['phone'])
    if d8.startswith('852'):
        d8 = d8[3:]
    if len(d8) == 8:
        correct = 'xx' if d8[0] in ('2', '3') else 'xx'
        if r['numberxx'] != correct:
            fixed_type += 1
            r['numberxx'] = correct
print(f'xxnumberxxxx: {fixed_type} x')

#
seen_phone = set()
seen_name = set()
cleaned = []
drop = Counter()
for r in rows:
    name = r['companyxx']
    d8 = re.sub(r'\D', '', r['phone'])
    if d8.startswith('852'):
        d8 = d8[3:]
    nk = namekey(name)
    if excluded(name, ''):
        drop['xxxx'] += 1; continue
    if FINANCE_STRICT.search(name):
        drop['xxfinancex'] += 1; continue
    if GIANT.search(name):
        drop['publiccoxxxx'] += 1; continue
    if PURE_CONSULT.search(name) and not CONSULT_KEEP.search(name):
        drop['xxx'] += 1; continue
    if re.search(r'\bdirectory\b', name, re.I):
        drop['xx/yellowpagesxcompanyx'] += 1; continue
    if re.search(r'\bswire\b|\bjardine\b|\bhutchison\b|\bwharf\b|\bsino land\b', name, re.I):
        drop['publiccoxxxx(xx/xx/xx/xxxx)'] += 1; continue
#
    blob = f"{name} {r['email']} {r['xsourcexx']}"
    if re.search(r'\.gov(\.rg)?\b|gcn\.gov|government|Gov[\'’]?t\b|\bGovernment\b|Observatory|xxx|legco|xx|xxx|xx|xxx|xxx|xx|xxx|healthdept|labourdept|marinedept|aviationdept|the regionpost|customs|police|xxxx|xxxaffairs|xaffairsx|xxxx|x\s*x\s*x\s*x', blob, re.I):
        drop['governmentxx(emailxx/xxx)'] += 1; continue
    if re.search(r'chamber\.org\.rg', blob, re.I):
        drop['chamberemail(chamber.org.example)'] += 1; continue
    if re.search(r'@(group\.calendar\.)?google\.com|@docs\.google|@sites\.google|@googlegroups', r['email'], re.I):
        drop['xemail(Googlexx/xxxxxenterpriseemail)'] += 1; continue
    if DIRTY_NAME.search(name):
        drop['xcompanyx'] += 1; continue
    if d8 in seen_phone:
        drop['xxphone'] += 1; continue
    if nk and nk in seen_name:
        drop['xxcompanyx'] += 1; continue
    seen_phone.add(d8)
    if nk:
        seen_name.add(nk)
    cleaned.append(r)
print(f'xxxx {sum(drop.values())} x:', dict(drop))
rows = cleaned

others = [r for r in rows if 'siteA' not in (r['datasource'] or '').lower()]
siteA = [r for r in rows if 'siteA' in (r['datasource'] or '').lower()]
print(f'association/xxsource: {len(others)} x | SiteA: {len(siteA)} x')

# ---------- 2) xxxx ----------
#
siteA_sorted = sorted(
    siteA,
    key=lambda r: (0 if r['email'].strip() else 1,
                   0 if r['numberxx'] == 'xx' else 1))
need = TARGET - len(others)
main = others + siteA_sorted[:need]
backup = siteA_sorted[need:]
print(f'xx: {len(main)} x (association/xx {len(others)} + SiteA {need})')
print(f'xxx: {len(backup)} x')

# ---------- 3) xx ----------
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']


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
        print('openpyxl xxx, xx xlsx xx')


write_out(main, MAIN_XLSX, MAIN_CSV)
write_out(backup, BAK_XLSX, BAK_CSV)
print('xxx 4 xxx')

# ---------- 4) xxxxx(xx) ----------
issues = Counter()
detail = {}


def add(cat, r):
    issues[cat] += 1
    detail.setdefault(cat, []).append(f"{r['companyxx'][:40]} | {r['phone']} | {r['xsourcexx'][:60]}")


phones_seen = {}
names_seen = {}
for i, r in enumerate(main):
    name, phone, ptype = r['companyxx'], r['phone'], r['numberxx']
    link, cat, mail = r['xsourcexx'], r['xx'], r['email']
    if not name.strip():
        add('xcompanyx', r)
#
    if not PHONE_FMT.fullmatch(phone):
        add('phonexxxx', r)
    else:
        d = re.sub(r'\D', '', phone)
        if d.startswith('852'):
            d = d[3:]
        if ptype == 'xx' and d[0] in MOBILE_HEAD:
            add('numberxxxxxxx(xxxxxxxx)', r)
        if ptype != 'xx' and d[0] not in MOBILE_HEAD:
            add('numberxxxxxxx(xxxxxxxx)', r)
#
    d8 = re.sub(r'\D', '', phone)
    if d8.startswith('852'):
        d8 = d8[3:]
    if d8 in phones_seen:
        add('phonexx', r)
    phones_seen.setdefault(d8, name)
    nk = namekey(name)
    if nk and nk in names_seen:
        add('companyxxx', r)
    names_seen.setdefault(nk, name)
#
    if not link.strip():
        add('xxsourcexx', r)
    if not cat.strip():
        add('xxx', r)
    if mail.strip() and '@' not in mail:
        add('emailxxxx', r)
#
    if BANNED.search(link) or BANNED.search(r['datasource']):
        add('governmentsourcexHRxxxsource', r)
#
    if excluded(name, ''):
        add('xxxxxxxxx', r)
    if FINANCE_STRICT.search(name):
        add('xxfinancexxx', r)
    if GIANT.search(name):
        add('publicco/xxxxxx', r)
    if PURE_CONSULT.search(name) and not CONSULT_KEEP.search(name):
        add('xxxcompanyxx', r)
#
    if DIRTY_NAME.search(name):
        add('xcompanyxxx', r)

#
all_keys = set(namekey(r['companyxx']) + '|' + r['phone'] for r in rows)
main_keys = set(namekey(r['companyxx']) + '|' + r['phone'] for r in main)
bak_keys = set(namekey(r['companyxx']) + '|' + r['phone'] for r in backup)
completeness = {
    'xxxx': len(rows),
    'xx+xx': len(main) + len(backup),
    'xxxx(xx0)': len(main_keys & bak_keys),
    'xxxx(xx0)': len(all_keys - main_keys - bak_keys),
}

#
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

#
src = Counter(r['datasource'] for r in main)
#
cats = Counter(r['xx'] for r in main)
#
withmail = sum(1 for r in main if r['email'].strip())
landline = sum(1 for r in main if r['numberxx'] == 'xx')

# ---------- 5) xx ----------
ok = sum(issues.values()) == 0
lines = []
lines.append('# xx 10,000 xxxxxxxx\n')
lines.append(f'- xxxx: 2026-11-20 (xxxxxx)')
lines.append(f'- xx: `data/rg_contacts_main10000.xlsx/.csv` — **{len(main)} x**')
lines.append(f'- xx: `data/rg_contacts_backup.xlsx/.csv` — **{len(backup)} x**')
lines.append(f'- xxxx: association/xxsource {len(others)} xxxxxx + SiteA {need} x(xemailxx、xxxx)\n')
lines.append('## x、xxxx\n')
if ok:
    lines.append('**✅ xxxx, 0 xx**\n')
else:
    lines.append(f'**❌ xx {sum(issues.values())} xxx**\n')
lines.append('| xxx | xx |')
lines.append('|---|---|')
lines.append(f'| xx = 10,000 | {"✅" if len(main) == 10000 else "❌ " + str(len(main))} |')
for cat, n in issues.most_common():
    lines.append(f'| {cat} | ❌ {n} |')
if ok:
    for k in ['phonexxxx', 'xxxxxxx', 'phonexx', 'companyxxx', 'xxsourcexx', 'xxx',
              'governmentsource/HRxxxsource', 'xxxxxx', 'publiccoxxxx', 'xxx', 'xcompanyx', 'emailxx']:
        lines.append(f'| {k} | ✅ 0 |')
lines.append(f'| xx+xx=xx, xxxxxx | {"✅" if completeness["xxxx(xx0)"]==0 and completeness["xxxx(xx0)"]==0 else "❌"} '
             f'(xx {completeness["xxxx(xx0)"]}, xx {completeness["xxxx(xx0)"]}) |')
lines.append(f'| Excel x CSV xxxx | {"✅ 0 xx" if diff == 0 else "❌ " + str(diff)} |')
lines.append('')
lines.append('## x、xxxx\n')
lines.append('| xx | xx |')
lines.append('|---|---|')
lines.append(f'| xx / xx | {landline} / {len(main)-landline} |')
lines.append(f'| xemail | {withmail} x ({withmail*100//len(main)}%) |')
lines.append(f'| xsourcex | {len(src)} x |')
lines.append('')
lines.append('## x、xsourcexx(xx)\n')
lines.append('| xsource | xx |')
lines.append('|---|---|')
for k, v in src.most_common():
    lines.append(f'| {k} | {v} |')
lines.append('')
lines.append('## x、xxxx(xx, x 20)\n')
lines.append('| xx | xx |')
lines.append('|---|---|')
for k, v in cats.most_common(20):
    lines.append(f'| {k} | {v} |')
if detail:
    lines.append('\n## x、xxxx(x 5 x/x)\n')
    for cat, exs in detail.items():
        lines.append(f'\n**{cat} ({issues[cat]})**')
        for e in exs[:5]:
            lines.append(f'- {e}')

rep = os.path.join(BASE, 'xxxx_xx10000.md')
with open(rep, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines) + '\n')
print('xxxx ->', rep)
print('xxxx:', sum(issues.values()))
if issues:
    for c, n in issues.most_common(15):
        print('  ❌', c, n)
sys.exit(0 if ok else 1)
