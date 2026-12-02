# -*- coding: utf-8 -*-
"""x12x：HRxxxxxxxx + xxxxxxx（xx）"""
import openpyxl, re, collections, sys
sys.stdout.reconfigure(encoding='utf-8')

wb = openpyxl.load_workbook('data/contacts_data.xlsx', read_only=True, data_only=True)
rows = [r for r in wb['contacts'].iter_rows(values_only=True)][1:]
wb.close()
rows = [r for r in rows if any(c is not None and str(c).strip() for c in r)]
print('xx:', len(rows))

#
GROUPS = {
 'secretarycompany/companyxx': ['secretary','secretarial','company formation','incorporation','company registry',
        'business centre','business center','registered office','virtual office','company secretary',
        'secretary','secretary','companysecretary','companysecretary','xxcompany','xxcompany','companyxx','companyxx','xxxx','xxxx'],
 'xx/xx/xx': ['accountant','accounting','audit','auditing','auditors','cpa','certified public',
        'taxation','tax advisor','bookkeeping','xx','xx','xx','xx','xaffairs','xx','xx','xx'],
 'xx/xx/xxxx': ['consulting','consultancy','consultant','advisory services','management consulting',
        'business consulting','xx','xx','xx','xx'],
 'xx/xx/xx': ['employment agency','recruitment','manpower','staffing','human resources',' labour service',
        'xx','xx','xaffairs','xx','xxxx','xxxx'],
 'xx/realestate/xx': ['property management','real estate','estate agent','property agency','property development',
        'xx','xx','realestate','realestate','xx','xx'],
 'association/chamber/xx/xx': ['association','chamber of commerce','society','trade union','labor union',
        'federation','council','committee','institute','association','association','chamber','chamber','xx','xx','xxx','xxx','xxx','xxx'],
 'religionxx': ['church','temple','monastery','chapel','mosque','synagogue','gospel','christian',
        'buddhist','taoist','religious','mission','seminary','church','church','church','temple','temple','xx','xx','x','x','xx','x','xx','xx','xx'],
 'xx/fundx/xx': ['charity','charitable','foundation','-endowment','trust company','trustee',
        'xx','fundx','fundx','xx','xx'],
 'xx/xx/xx(xxx)': ['travel agency','tourism','hotel','restaurant','catering','cafe','coffee shop',
        'xxx','xx','xx','xx','xx','xx','xx','xx'],
}
for g, kws in GROUPS.items():
    hits = []
    seen = set()
    for r in rows:
        name = str(r[0] or '')
        nl = name.lower()
        for kw in kws:
            if kw in nl:
                key = (str(r[0]), str(r[1]))
                if key not in seen:
                    seen.add(key)
                    hits.append((name, str(r[1]), kw))
                break
    print(f'\n===== {g}: {len(hits)} =====')
    for n, p, kw in hits[:60]:
        print(f'   [{kw}] {n} | {p}')
    if len(hits) > 60:
        print(f'   ... xx {len(hits)-60} x')

#
SUFFIX = ['ltd','limited','co','company','corp','corporation','inc','ft','fty','factory','mfy','mfgy',
          'manufactory','ind','industrial','industry','ent','enterprise','trading','trade','service','serv',
          'works','workshop','store','shop','center','centre','group','holdings','international','solution',
          'system','technology','tech','engineering','engrg','constn','construction']
noncorp = []
for r in rows:
    name = str(r[0] or '')
    nl = name.lower()
    toks = re.findall(r'[a-z]+', nl)
    if not any(t in SUFFIX for t in toks) and not re.search(r'[\u4e00-\u9fff]', name):
        noncorp.append((name, str(r[1])))
print(f'\n===== xxxcompanyxx(xenterprisexx/xxx): {len(noncorp)} =====')
for n, p in noncorp[:80]:
    print('   ', n, '|', p)

print('\n=== xxxx ===')
