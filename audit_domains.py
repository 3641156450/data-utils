# -*- coding: utf-8 -*-
"""
audit_domains.py
xxxxxx: xxxx+xxxxxxsourcexxxxxxx, x QA xxxxxxxx。
xxxxxxxxxx——xxxxxxxxxxxxxxxx。
xx: xxxxxx.md
xx: python audit_domains.py
"""
import csv
import os
import re
from collections import Counter
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(BASE, 'data', 'rg_contacts_main10000.csv')
BAK = os.path.join(BASE, 'data', 'rg_contacts_backup.csv')
REPORT = os.path.join(BASE, 'xxxxxx.md')

# QA xxxx(x audit_qa_checklist.py xx) + governmentxx
BAN_PATTERNS = [
    ('yelo.rg', r'yelo'),
    ('the regionyellowpages yp.com.rg', r'yp\.com\.rg|yellowpage|yellow\.rg'),
    ('SiteG', r'siteG'),
    ('Google', r'google\.'),
    ('HKTB xxxxx', r'hktb'),
    ('SiteH xxx', r'siteH|partnernet|sourcing\.hktc'),
    ('tid.gov.example', r'tid\.gov'),
    ('chamber.org.example chamber', r'chamber\.'),
    ('cma.org.example xchamber', r'cma\.org'),
    ('mihuiii', r'mihuiii'),
    ('fsica', r'fsica'),
    ('hkfemc', r'hkfemc'),
    ('hksme', r'hksme'),
    ('bd.gov.example xxx', r'bd\.gov'),
    ('emsd.gov.example xxx', r'emsd|wastereduction'),
    ('opendata.example', r'data\.gov'),
    ('governmentxxxx', r'\.gov\.rg|\.gov\b'),
]

all_rows = []
for tag, path in [('xx', MAIN), ('xx', BAK)]:
    with open(path, encoding='utf-8-sig', newline='') as f:
        rs = list(csv.DictReader(f))
    for r in rs:
        r['_tag'] = tag
    all_rows.extend(rs)
print(f'xx+xxx {len(all_rows)} x')


def domains_of(link):
    try:
        u = urlparse(link.strip())
        host = (u.netloc or '').lower()
        host = host.split('@')[-1].split(':')[0]
        if host.startswith('www.'):
            host = host[4:]
        return host
    except Exception:
        return '(xxxx)'


#
dom_count = Counter()
dom_rows = {}
no_host = 0
for r in all_rows:
    dom = domains_of(r['xsourcexx'])
    if not dom or dom == '(xxxx)':
        no_host += 1
        continue
    dom_count[dom] += 1
    dom_rows.setdefault(dom, r)
print(f'xxxxxxxx: {no_host}')

print(f'xxxxxxxxx: {len(dom_count)} x')

#
hits = []
for dom, n in dom_count.items():
    for label, pat in BAN_PATTERNS:
        if re.search(pat, dom, re.I):
            hits.append((dom, n, label))

lines = []
lines.append('# xxxxxxxxx（xx + xxxxx）\n')
lines.append(f'- xxxx: xxxx {len(all_rows):,} xxsourcexxxxxx**xxxxx**（xxxxxxx），x QA xxxxxxxx')
lines.append(f'- xxxxxxxx: **{len(dom_count)} x**\n')
lines.append('## x、xxxx\n')
if hits:
    lines.append(f'**❌ xx {len(hits)} xxx:**\n')
    for dom, n, label in hits:
        lines.append(f'- `{dom}` ({n} x) ← x QA xxx: {label}')
else:
    lines.append('**✅ xxxxxxxx QA 17 xxxxx（xgovernmentxxxx），0 xx。**\n')

lines.append('\n## x、xxxxxxxxxx（xxx，xxxxxxx）\n')
lines.append('| # | xx | xx | xx |')
lines.append('|---|---|---|---|')
for i, (dom, n) in enumerate(sorted(dom_count.items(), key=lambda x: -x[1]), 1):
    lines.append(f'| {i} | {dom} | {n} | ✅ xx QA xxxx |')

lines.append('\n## x、QA 17 xxxxxxxxx\n')
lines.append('| # | QA xxx | xxxxxxxx |')
lines.append('|---|---|---|')
for i, (label, pat) in enumerate(BAN_PATTERNS, 1):
    n = sum(1 for dom in dom_count if re.search(pat, dom, re.I))
    lines.append(f'| {i} | {label} | {"✅ 0" if n == 0 else "❌ " + str(n)} |')

with open(REPORT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines) + '\n')
print('xx ->', REPORT)
print('xx:', hits if hits else 'x')
print()
print('xxxx:')
for dom, n in dom_count.most_common():
    print(f'  {n:6d}  {dom}')
