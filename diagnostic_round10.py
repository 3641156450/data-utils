# -*- coding: utf-8 -*-
"""x10xxxxx：xxxx，xxxxxxxxxxxxxxx。"""
import re, io, sys, collections
import openpyxl

sys.stdout.reconfigure(encoding='utf-8')
XLSX = 'data/contacts_data.xlsx'
wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
ws = wb['contacts']
rows = list(ws.iter_rows(values_only=True))
hdr = rows[0]
data = [dict(zip(hdr, r)) for r in rows[1:] if any(c is not None and str(c).strip() != '' for c in r)]
print('TOTAL', len(data))

#
emails = [d for d in data if d.get('email') not in (None, '')]
print('\n=== A. emailxx ===', len(emails))
for d in emails[:30]:
    print(' ', d['companyxx'], '|', d['email'])

#
srcs = collections.Counter(d['xsourcexx'] for d in data)
print('\n=== B. xsourcexxxxx ===', len(srcs))
for k, v in srcs.most_common(30):
    print(' ', v, k)

#
def digits(t): return re.sub(r'\D', '', str(t or '').replace('+852', ''))
bad_type = []
pref = collections.Counter()
for d in data:
    dg = digits(d['phone'])
    pref[dg[:1]] += 1
    first = dg[0] if dg else ''
    typ = d['numberxx']
    expect = 'mobile' if first in '456789' else ('landline' if first in '23' else '??')
    if typ != expect:
        bad_type.append((d['companyxx'], d['phone'], typ, expect, dg[:2]))
print('\n=== C. numberxxxxx ===', len(bad_type))
for x in bad_type[:40]: print(' ', x)
print(' xxxx:', dict(sorted(pref.items())))

#
bad_len = [(d['companyxx'], d['phone'], len(digits(d['phone']))) for d in data if len(digits(d['phone'])) != 8]
print('\n=== D. phonexx!=8 ===', len(bad_len))
for x in bad_len[:40]: print(' ', x)

#
bytel = collections.defaultdict(list)
for d in data:
    bytel[digits(d['phone'])].append(d['companyxx'])
dup_tel = {k: v for k, v in bytel.items() if len(v) > 1}
print('\n=== E. xphonexcompany ===', len(dup_tel))
for k, v in list(dup_tel.items())[:60]:
    print(' ', k, '->', v)

#
KW = {
 'secretary/xx/xx':['secretary','secretarial','accounting','accountant','audit','bookkeeping','company formation','incorporation'],
 'xx/xx':['consulting','consultant','advisory','adviser'],
 'realestate/xx':['property','real estate','realty','estate agent','land development'],
 'insurance/securities/bank/fund':['insurance','securities','stockbroker','banking','asset management','fund management','venture capital'],
 'association/chamber/xx':['association','assn','chamber of commerce','federation','society','union','council'],
 'government/xxxx':['government','department','bureau','authority','commission','legislative','district council','hksar'],
 'education':['university','college','school','academy','institute of education'],
 'medical':['hospital','clinic','medical','pharmacy','dental','healthcare'],
 'law':['law firm','lawyer','solicitor','barrister','legal'],
 'religion':['church','temple','cathedral','ministry','gospel'],
 'xx/xx(xxxx)':['trading','trade co','import export','forwarding','logistics'],
}
for cat, words in KW.items():
    hits = []
    for d in data:
        n = (d['companyxx'] or '').lower()
        for w in words:
            if w in n:
                hits.append((d['companyxx'], d['phone'], w))
                break
    print(f'\n=== F[{cat}] ===', len(hits))
    for h in hits[:40]: print(' ', h)

#
bad_name = []
for d in data:
    n = str(d['companyxx'] or '')
    if len(n.strip()) <= 2 or re.search(r'https?://|@|\+852|\d{4}\s?\d{4}', n):
        bad_name.append((n, d['phone']))
print('\n=== G. companyxxx ===', len(bad_name))
for x in bad_name[:40]: print(' ', x)

#
hidden = []
for d in data:
    n = str(d['companyxx'] or '')
    if re.search(r'[\u200b-\u200f\u2060\ufeff\u00a0\u3000\x00-\x1f]', n):
        hidden.append((repr(n), d['phone']))
print('\n=== H. xxxx ===', len(hidden))
for x in hidden[:40]: print(' ', x)
