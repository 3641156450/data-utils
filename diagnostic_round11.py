# -*- coding: utf-8 -*-
"""x11xxxxxxxxxx（xx，xxxdata）"""
import openpyxl, re, collections, sys, unicodedata
sys.stdout.reconfigure(encoding='utf-8')

wb = openpyxl.load_workbook('data/contacts_data.xlsx', read_only=True, data_only=True)
rows = [r for r in wb['contacts'].iter_rows(values_only=True)]
wb.close()
body = [r for r in rows[1:] if any(c is not None and str(c).strip() for c in r)]
print('xx:', len(body))

# ---------- 1. companyx mojibake（UTF-8xxxxlatin1）xxxx ----------
#
MOJI = re.compile(r'[\u00c0-\u00ff\u0080-\u009f]')
moji_hits = []
for r in body:
    name = str(r[0] or '')
    if MOJI.search(name):
        moji_hits.append((name, str(r[1])))
print('\n[1] companyxxxxx(mojibake):', len(moji_hits))
for n, p in moji_hits[:40]:
    print('   ', repr(n), p)

# ---------- 2. companyxxxxx（xxxx/xx/xx/xx/xxx） ----------
weird = []
for r in body:
    name = str(r[0] or '')
    if (len(name.strip()) < 3 or
        re.search(r'[\x00-\x1f\x7f\u200b-\u200f\ufeff]', name) or
        re.fullmatch(r'[\d\s]+', name) or
        '\n' in name or '\r' in name):
        weird.append((name, str(r[1])))
print('\n[2] companyxxx(xx/xxxx/xxx/xx):', len(weird))
for n, p in weird[:40]:
    print('   ', repr(n), p)

# ---------- 3. numberxxxxxxx（xx vs landline/mobile） ----------
mismatch = []
for r in body:
    tel = re.sub(r'\D', '', str(r[1] or ''))
    if tel.startswith('852'):
        tel = tel[3:]
    typ = str(r[2] or '')
    first = tel[0] if tel else ''
#
    expect_mobile = first in '456789'
    expect_land = first in '23'
    if typ == 'mobile' and expect_land:
        mismatch.append((str(r[0]), str(r[1]), typ, first))
    if typ == 'landline' and expect_mobile:
        mismatch.append((str(r[0]), str(r[1]), typ, first))
print('\n[3] numberxxxxxxx:', len(mismatch))
for x in mismatch[:40]:
    print('   ', x)

# ---------- 4. the regionnumberxxxxx（xx/xx） ----------
badphone = []
for r in body:
    tel = re.sub(r'\D', '', str(r[1] or ''))
    if tel.startswith('852'):
        tel = tel[3:]
    if len(tel) != 8 or tel[0] not in '23456789':
        badphone.append((str(r[0]), str(r[1])))
print('\n[4] numberxxxx(x8x/xxxx):', len(badphone))
for x in badphone[:40]:
    print('   ', x)

# ---------- 5. xphonexcompany ----------
telmap = collections.defaultdict(list)
for r in body:
    tel = re.sub(r'\D', '', str(r[1] or ''))
    telmap[tel].append(str(r[0]))
dups = {k: v for k, v in telmap.items() if len(v) > 1}
print('\n[5] xphonexcompany:', len(dups))
for k, v in list(dups.items())[:40]:
    print('   ', k, '->', v)

# ---------- 6. xsourcexxxxx ----------
badurl = []
for r in body:
    u = str(r[5] or '')
    if not u.startswith('https://www.yelo.rg/') or ' ' in u:
        badurl.append((str(r[0]), u))
print('\n[6] xsourcexxxx:', len(badurl))
for x in badurl[:40]:
    print('   ', x)

# ---------- 7. xxxxxxxxx（xxx，xx） ----------
EXCLUDE = [
    # medical
    'clinic','hospital','dental','dentist','medical','pharmacy','pharmaceutical','healthcare','nursing','doctor','surgery','veterinar','xmed','xx','clinic','hospital','hospital','pharmacy','pharmacy','xx',
    # law
    'law firm','lawyer','solicitor','barrister','legal','attorney','notary','lawyer','lawyer','law',
    # education
    'school','college','university','education','academy','institute of','tutorial','xx','xx','school','school','education','university','university','training','training',
    # religion
    'church','temple','mosque','religious','buddhist','taoist','christian','church','church','temple','temple','xx','xx','church','religion',
    # finance
    'bank','insurance','securities','asset management','fund management','investment','finance','financial','capital','wealth','stock','futures','hedge','banking','veggie','bank','bank','insurance','insurance','securities','securities','finance','investment','investment','fund','xxxx',
#
    'company secretary','secretarial','incorporation','company formation','business centre','virtual office','serviced office','companysecretary','companysecretary','secretary','secretary','xxcompany','xxcompany',
#
    'government','ministry','department of','legislative','district council','hospital authority','government school','government','legco','legco','xxx','xxx','councillor','councillor','office','office',
#
    'association','society','foundation','federation','chamber of commerce','xx','xx','association','association','fundx','fundx','xxx','xxx','chamber','chamber',
]
hits = collections.defaultdict(list)
for r in body:
    name = str(r[0] or '').lower()
    for kw in EXCLUDE:
        if kw in name:
            hits[kw].append((str(r[0]), str(r[1])))
print('\n[7] xxxxxxx:', sum(len(v) for v in hits.values()), 'x', len(hits), 'xx')
for kw, v in sorted(hits.items(), key=lambda x: -len(x[1])):
    print('   [%s] %d -> %s' % (kw, len(v), [x[0] for x in v[:3]]))

# ---------- 8. companyxxx（xxxx） ----------
norm = collections.defaultdict(list)
for r in body:
    n = re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', str(r[0] or '').lower())
    if n:
        norm[n].append(str(r[0]))
dupname = {k: v for k, v in norm.items() if len(v) > 1}
print('\n[8] xxxcompanyxxx:', len(dupname))
for k, v in list(dupname.items())[:40]:
    print('   ', k, '->', v)

# ---------- 9. phonexxxx（xxx/xxxxxx） ----------
pref = collections.Counter()
for r in body:
    tel = re.sub(r'\D', '', str(r[1] or ''))
    if tel.startswith('852'):
        tel = tel[3:]
    pref[tel[:2]] += 1
print('\n[9] phonex2xxx:', sorted(pref.items()))

print('\n=== xxxx ===')
