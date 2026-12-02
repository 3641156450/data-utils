# -*- coding: utf-8 -*-
"""
mine_sweep_final.py — x 5 xxxxx（xxxx，xxxxxxxx）
xxx 10,000 xxxx 5 xxx:
  A. xxxx(xx)xxxxxx —— xxxxxxcompanyx, xxxxxxx
  B. emailxxxxx —— xxxxxxxx(gov/edu/org/xx/xxxx)
  C. xsourcexx netloc+path xxx —— xxxxx QA xxxx
  D. xxxxxxxcompanyx(x build_main_10000 x EXCLUDE xx: xx/xx/xx/xx/xx/xx/xx/xx/secretary/governmentxxxx)
  E. governmentxxxxxx(x GOV_ENTITY xx: xx/xx/xx/xaffairs/xaffairs/xx/xx/xx/xx/justicexx/court/legco/ofca...)
x: xx token xx(YP/SiteG/yelo/SiteH/HKTB/chamber/cma/mihuiii/fsica/hkfemc/hksme/google xxxx)
xx: xxxx_x5x.md + xxxx(xx/xxxxxxx)
xx: python mine_sweep_final.py
"""
import csv
import os
import re
import sys
from collections import Counter
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
# xx: python mine_sweep_final.py [dataxxx(xx data/) xx rg_contacts_main10000.csv]
TARGET_FILE = sys.argv[1] if len(sys.argv) > 1 else 'rg_contacts_main10000.csv'
SUFFIX = '_xxx' if 'backup' in TARGET_FILE else ''
MAIN_CSV = os.path.join(BASE, 'data', TARGET_FILE)
REPORT = os.path.join(BASE, f'xxxx_x5x{SUFFIX}.md')

rows = list(csv.DictReader(open(MAIN_CSV, encoding='utf-8-sig')))
print(f'xxxx: {len(rows)} x')

#
CAT_BAN = re.compile(
    r'med|medical|x|med|x|xx|xx|xx|xx|xx|xx|xx|xxx|xx|'
    r'x|law|lawxaffairs|legal|law\b|'
    r'education|school|training|training|college|school|education|academy|tutor|'
    r'religion|church|church|church|temple|xx|xx|xxx|xx|'
    r'finance|bank|bank|insurance|insurance|securities|securities|investment|investment|xaffairs|xx|credit|credit|xx|xx|xx|xx|xx|xx|xx|'
    r'financ|bank|insurance|securit|loan|mortgage|'
    r'secretary|secretary|secretarial|company registration|'
    r'government|government|gov\b', re.I)

#
NAME_WIDE = re.compile(
#
    r'xx|xx|xx|xx|xxxx|xxxx|xxxx|xmed|xx|xx|xx|xx|xx|xx|xx|xx|'
    r'xxxx|xx|xx|xx|xx|medicalxx|medicalxx|medicalxx|medicalxx|medx|medsci|medx|medx|xmed|xmed|'
    r'xmed|xmed|xmed|xmed|xxx|xxx|xxx|xx|xx|checkup|checkup|nursing|physiotherap|chiropract|'
    r'ophthalm|dermat|pediatric|orthopa|acupuncture|laborator|diagnostic|'
#
    r'xlawyer|xlawyer|lawyerx|lawyerx|lawyerxaffairs|lawyerxxx|notar|xxx|xxx|'
#
    r'educationxx|educationxx|xxx|xxxx|kindergarten|xxx|xx|xx|xx|'
#
    r'xx|xx|xxx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|'
#
    r'xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|'
    r'money exchange|money chang|lending|pawn|forex|'
#
    r'secretary|secretary|companyxx|companyxx|xxxaffairs|xxxx|xxxx|xxxx|'
#
    r'x\b|x\b|x\b|xx|xxx|xxx', re.I)
NAME_WIDE_WHITELIST = re.compile(
#
    r'xxx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|'
    r'xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|'
#
    r'xx|xx|xx|xx|xxx|xxx|xx|xx|xxxx|xxxx|'
    r'Emission Laboratory|xx|\bCourt\b(?!.*x)', re.I)

#
GOV_WIDE = re.compile(
    r'xxx|xxx|xxx|transportdept|transportdept|xaffairsx|xxx|xaffairsx|xxx|xxx|xxx|xxxx|xxxx|'
    r'xx|xx|xxxx|xxxx|xxxxx|xxxxx|xxxxx|xxxxx|postx|xxx|'
    r'xxx|xxx|xxxaffairs|xxxx|xxx|xxx|xxxx|xxxx|justicexx|justicexx|'
    r'xxx|xxx|court|court\b|legco|ofca|ird\.gov|gov\.rg|\.gov\b|'
    r'medxx|xxx|xxxxx|xxxxx|xxx|xxxx|xxxx|xxxxx|xxxxx|'
    r'xxxxx|xxxxx|xxxxx|xxxxx|financexxx|xxx|xxx|xxx|'
    r'xxx|xxx|xxxaffairs|xxxx|xxxx|xxxx|xxx|xxx|labourdept|xxx', re.I)

#
BANNED_DOMAINS = [
    'yp.com.rg', 'siteG.com', 'yelo.rg', 'tdctrade.com', 'siteH.com',
    'discoverregion.com', 'tid.gov.example', 'chamber.org.example', 'cma.org.example',
    'mihuiii.org.example', 'fsica.org', 'hkfemc.org.example', 'hksme.org',
    'bd.gov.example', 'emsd.gov.example', 'opendata.example', 'partnernet.siteH.com',
]
BANNED_TOKEN = re.compile(
    r'\byp\.com\.rg|siteG|yelo\.rg|siteH|tdctrade|discoverregion|hktb\b|'
    r'chamber\.org|cma\.org\.rg|mihuiii|fsica|hkfemc|hksme|'
    r'\.gov(\.rg)?\b|gcn\.gov|bd\.gov|emsd|data\.gov|tid\.gov|'
    r'google\.com/group|group\.calendar|docs\.google|sites\.google|googlegroups', re.I)

issues = Counter()
detail = {}


def add(cat, r, extra=''):
    issues[cat] += 1
    detail.setdefault(cat, []).append(
        f"{r['companyxx'][:45]} | {r['phone']} | {r['xx']} | {r['email'][:40]} | {r['xsourcexx'][:70]} {extra}")


for r in rows:
    name = r['companyxx']
    cat = r['xx']
    mail = r['email']
    link = r['xsourcexx']
    src = r['datasource']

#
    if CAT_BAN.search(cat):
        add('A-xxxxxxxxxx', r)

#
    m = re.search(r'@([A-Za-z0-9.\-]+)', mail)
    if m:
        dom = m.group(1).lower()
        if dom.endswith('.gov.example') or dom.endswith('.gov') or '.gov.' in dom:
            add('B-emailxgovernmentxx', r)
        if dom.endswith('.edu.example') or dom.endswith('.edu'):
            add('B-emailxeducationxx', r)
        if BANNED_TOKEN.search(mail):
            add('B-emailxxxtoken', r)
        if dom in ('example.com', 'test.com', 'email.com', 'localhost', 'domain.com'):
            add('B-xxemail', r)
        if re.match(r'^(noreply|no-reply|donotreply|postmaster|webmaster|abuse|admin)@', mail, re.I):
            add('B-xxemail(xenterprisecontactx)', r)

#
    try:
        net = (urlparse(link).netloc or '').lower()
    except ValueError:
        net = ''
    for bd in BANNED_DOMAINS:
        if net == bd or net.endswith('.' + bd):
            add('C-xsourcexxxxHRxxxx', r, f'[x={bd}]')
            break

#
    hit = NAME_WIDE.search(name)
    if hit and not NAME_WIDE_WHITELIST.search(name):
        add('D-companyxxxxxxxxx', r, f'[x={hit.group(0)}]')

#
    blob = f"{name} {mail} {link} {src}"
    ghit = GOV_WIDE.search(blob)
    if ghit and not NAME_WIDE_WHITELIST.search(name):
        w = ghit.group(0)
        if w.lower() == 'court' or w.lower() == 'ofca':
            ghit = None  # xxxxxx: court=xxx, OFCA x URL base64 id
    if ghit and not NAME_WIDE_WHITELIST.search(name):
        add('E-governmentxxxxxxx', r, f'[x={ghit.group(0)}]')

#
    tok = BANNED_TOKEN.search(f"{link} {mail} {src}")
    if tok:
        add('F-xxxxtokenxx', r, f'[x={tok.group(0)}]')

#
email_domains = Counter()
for r in rows:
    m = re.search(r'@([A-Za-z0-9.\-]+)', r['email'])
    if m:
        email_domains[m.group(1).lower()] += 1

#
link_domains = Counter()
for r in rows:
    try:
        net = (urlparse(r['xsourcexx']).netloc or '').lower()
        if net:
            link_domains[net] += 1
    except ValueError:
        pass

#
ph = Counter(re.sub(r'\D', '', r['phone'])[-8:] for r in rows)
dup_ph = {k: v for k, v in ph.items() if v > 1}
nk = Counter(re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', r['companyxx'].lower()) for r in rows)
dup_nm = {k: v for k, v in nk.items() if v > 1 and k}

#
ok = sum(issues.values()) == 0 and not dup_ph and not dup_nm
L = []
L.append('# xxxx — x 5 xxxxx\n')
L.append('- xx: 2026-11-20  |  xx: `data/rg_contacts_main10000.xlsx/.csv` xx 10,000 x')
L.append('- xxxxxxxxx(`mine_sweep_final.py`), xxxxxxxxxxxxx\n')
L.append('## x、xx\n')
if ok:
    L.append('**✅ xx 0 x**\n')
else:
    L.append(f'**❌ xx {sum(issues.values())} x, xxxxx**\n')
L.append('| xxxx | xxx |')
L.append('|---|---|')
dims = ['A-xxxxxxxxxx', 'B-emailxgovernmentxx', 'B-emailxeducationxx', 'B-emailxxxtoken',
        'B-xxemail', 'B-xxemail(xenterprisecontactx)', 'C-xsourcexxxxHRxxxx',
        'D-companyxxxxxxxxx', 'E-governmentxxxxxxx', 'F-xxxxtokenxx']
for d in dims:
    L.append(f'| {d} | {"✅ 0" if issues[d]==0 else "❌ "+str(issues[d])} |')
L.append(f'| phonexx | {"✅ 0" if not dup_ph else "❌ "+str(len(dup_ph))} |')
L.append(f'| companyxxx | {"✅ 0" if not dup_nm else "❌ "+str(len(dup_nm))} |')
L.append('')
L.append('## x、emailxxxxx(x %d x)\n' % len(email_domains))
L.append('| xx | xx |')
L.append('|---|---|')
for k, v in email_domains.most_common():
    flag = ''
    if any(s in k for s in ('gov', 'edu', 'google', 'siteG', 'yp.com')):
        flag = ' ⚠️'
    L.append(f'| {k} | {v}{flag} |')
L.append('')
L.append('## x、xsourcexxxxxxx(x %d x)\n' % len(link_domains))
L.append('| xx | xx |')
L.append('|---|---|')
for k, v in link_domains.most_common():
    L.append(f'| {k} | {v} |')
if detail:
    L.append('\n## x、xxxx(xx)\n')
    for c, exs in detail.items():
        L.append(f'\n**{c} ({issues[c]})**')
        for e in exs:
            L.append(f'- {e}')
with open(REPORT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(L) + '\n')
print('xx ->', REPORT)
print('xxxx:', sum(issues.values()), '| phonexx:', len(dup_ph), '| xxx:', len(dup_nm))
if issues:
    for c, n in issues.most_common():
        print('  ❌', c, n)
sys.exit(0 if ok else 1)
