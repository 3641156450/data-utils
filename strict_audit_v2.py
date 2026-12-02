#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xxxxxxx v2 —— xxxxx8xxxxx。
xxx: 20xxxxx/xx/companyxxx/xxxxxx/xxxx/xsourcexx/xxxx。
xx,xxdata。xx STRICT_AUDIT_V2.md xx。
"""
import json, re, os, csv
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(BASE + '/data/final_10000.json', encoding='utf-8'))
findings = []

def rec(section, level, msg, examples=None):
    findings.append((section, level, msg, examples or []))

#
p20 = [x for x in d if x['_rawphone'].startswith('20')]
rec('1.xxxx', 'FAIL' if p20 else 'PASS', f'20xxxxxxx: {len(p20)} x',
    [f"{x['companyxx'][:40]}|{x['phone']}" for x in p20[:15]])
#
seg2 = Counter(x['_rawphone'][:2] for x in d if x['_rawphone'].startswith('2'))
rec('1.xxxx', 'INFO', f'2xxxxxxxx: {dict(sorted(seg2.items()))}')

#
garb = re.compile(r'ï¿½|Ã[^\x00-\x7f]|Â|â€|&amp;|&nbsp;|&#\d+|\\u[0-9a-f]{4}|\ufffd|\?{3,}')
gar = [x for x in d if garb.search(x['companyxx'])]
rec('2.xxxx', 'FAIL' if gar else 'PASS', f'companyxxx/HTMLxxxx: {len(gar)} x',
    [repr(x['companyxx']) for x in gar[:15]])

#
#
short = [x for x in d if (len(re.sub(r'\s','',x['companyxx'])) < 3
          and not re.search(r'[\u4e00-\u9fff]', x['companyxx']))]
longn = [x for x in d if len(x['companyxx']) > 120]
digit = [x for x in d if re.fullmatch(r'[\d\s]+', x['companyxx'])]
space = [x for x in d if x['companyxx'] != x['companyxx'].strip() or '  ' in x['companyxx']]
rec('3.companyxxx', 'FAIL' if (short or longn or digit or space) else 'PASS',
    f'xx{len(short)} / xx{len(longn)} / xxx{len(digit)} / xxxx{len(space)}',
    [repr(x['companyxx']) for x in (short+longn+digit+space)[:15]])

#
deep = re.compile(
    r'asset management|wealth|capital|ventures|holdings|securities|advisory|consulting|'
    r'leasing|credit|mortgage|underwrit|broker|fund management|private equity|'
    r'insurance|assurance|reinsur|actuar|pharma|biotech|clinic|diagnostic|laborator|'
    r'dental|optomet|pediatric|psycholog|veterinar|attorney|notary|barrister|'
    r'amenities|tutorial|kindergarten|academy|institute of|seminary|'
    r'xxxx|xx|xx|xx|xxinvestment|xx|credit|xx|securities|xx|xx|fundxx|xx|'
    r'xx|insurance|pharma|xxxx|xx|xxxx|xx|xx|xx|xx|xmed|lawyer|xx|'
    r'xx|kindergarten|xxx|college|xxx|xcollege', re.I)
#
deep_hits = [x for x in d if deep.search(x['companyxx'])]
rec('4.xxxx', 'REVIEW', f'xxxxxxx {len(deep_hits)} x(xxxxxxfinance/medical/xxxx)',
    [f"{x['companyxx'][:50]}|{x['xx']}" for x in deep_hits[:25]])

#
addr_map = defaultdict(list)
for x in d:
    a = re.sub(r'\s+','', x.get('_address','')).lower()
    if len(a) > 12:
        addr_map[a].append(x)
cross = []
for a, group in addr_map.items():
    if len(group) > 1:
#
        for i in range(len(group)):
            for j in range(i+1, len(group)):
                n1 = re.sub(r'[^a-z0-9\u4e00-\u9fff]','',group[i]['companyxx'].lower())
                n2 = re.sub(r'[^a-z0-9\u4e00-\u9fff]','',group[j]['companyxx'].lower())
                if n1 in n2 or n2 in n1 or (len(n1)>8 and len(n2)>8 and n1[:12]==n2[:12]):
                    cross.append((group[i],group[j]))
rec('5.xxxxxx', 'FAIL' if cross else 'PASS', f'xxx+xxcompanyxxxxx {len(cross)} x',
    [f"{g[0]['companyxx'][:35]}|{g[0]['phone']} <> {g[1]['companyxx'][:35]}|{g[1]['phone']}" for g in cross[:20]])

#
badpre = [x for x in d if x['_rawphone'][0] in '01']
rec('6.numberxx', 'FAIL' if badpre else 'PASS', f'0/1xxxxnumber {len(badpre)} x',
    [x['phone'] for x in badpre[:10]])

#
mail = [x for x in d if x.get('email','').strip()]
rec('7.emailx', 'INFO', f'xxemail {len(mail)} x(xxxxxxx)',
    [x['email'] for x in mail[:5]])

#
badurl = [x for x in d if not re.match(r'https?://', x.get('xsourcexx',''))]
rec('8.xsourcexx', 'FAIL' if badurl else 'PASS', f'xxxsourcexx {len(badurl)} x',
    [x['xsourcexx'] for x in badurl[:10]])

#
nocat = [x for x in d if not x.get('xx','').strip()]
rec('9.xx', 'FAIL' if nocat else 'PASS', f'xxxx {len(nocat)} x')

#
tc = Counter(x['numberxx'] for x in d)
rec('10.numberxx', 'INFO', f'xx{tc.get("xx",0)} / xx{tc.get("xx",0)}')

#
lines = ['# xxxxxx v2（xxx，xxxxx8x）', '']
lines.append(f'xxxx: final_10000.json x {len(d)} x')
lines.append('')
fails = 0
for section, level, msg, ex in findings:
    mark = {'PASS':'✅','FAIL':'❌','REVIEW':'⚠️','INFO':'ℹ️'}[level]
    lines.append(f'## {mark} {section}: {msg}')
    if level == 'FAIL':
        fails += 1
    for e in ex[:12]:
        lines.append(f'   - {e}')
    lines.append('')
lines.append(f'---')
lines.append(f'FAIL x: {fails}')
open(BASE + '/STRICT_AUDIT_V2.md','w',encoding='utf-8').write('\n'.join(lines))
print('\n'.join(lines))
