#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xxxxxxassociationxxdata，clean+xx+HRxxxx，xx assoc_contacts.xlsx/csv。"""
import re, sys, json, csv, io, os
import openpyxl
sys.stdout.reconfigure(encoding="utf-8")

recs=[]
# hkkp + hkmma ids from earlier
d=json.load(open('data/assoc_hkkp_hkmma.json',encoding='utf-8'))
for name,tel in d['hkkp']:
    recs.append({'name':name,'tel':tel,'source':'hkkp','category':'xxmfg'})
# hkmma
recs+=json.load(open('data/assoc_hkmma.json',encoding='utf-8'))
# hktahk / hkiaia from assoc_all
allrecs=json.load(open('data/assoc_all.json',encoding='utf-8'))
for r in allrecs:
    if r['source'] in ('hktahk','hkiaia'):
        recs.append(r)

print('xxxx:',len(recs))

# clean
def clean_name(n):
    n=re.sub(r'^(xx|companyxx|A\s|B\s|C\s)','',n.strip())
    n=re.sub(r'\s+',' ',n)
    return n.strip(' :：,，-')
def clean_tel(t):
    t=re.sub(r'\D','',t)
    if len(t)==8 and t[0] in '23569': return t[:4]+' '+t[4:]
    if len(t)==11 and t.startswith('852'): return t[3:7]+' '+t[7:]
    return None
def norm(n): return re.sub(r'[^a-z0-9\u4e00-\u9fff]','',n.lower())

cleaned=[]; seen=set()
for r in recs:
    n=clean_name(r['name']); t=clean_tel(r['tel'])
    if not n or len(n)<3 or not t: continue
#
    if re.search(r'(association|chamber|xx|xx|xx|Association|Chamber|Government|Hospital|University|School|Bank|Insurance|Church|church)$',n,re.I): continue
    k=norm(n)+'|'+t.replace(' ','')
    if k in seen: continue
    seen.add(k)
    cleaned.append({
        'companyxx':n,
        'phone':'+852 '+t,
        'numberxx':'xx' if t[0] in '23' else 'xx',
        'email':'',
        'datasource':r['source'],
        'xsourcexx':{'hkkp':'https://www.hkkp.org/tc/membership-tc.html',
                  'hkmma':'https://www.hkmma.org.example/co-list.php',
                  'hktahk':'https://www.hktahk.com/members-ch/',
                  'hkiaia':'http://www.hkiaia.org/en/membership/member-list/'}.get(r['source'],''),
        'xx':r['category'],
    })

print('cleanxxx:',len(cleaned))
#
wb=openpyxl.Workbook(); ws=wb.active; ws.title='contacts'
hdr=['companyxx','phone','numberxx','email','datasource','xsourcexx','xx']
ws.append(hdr)
for r in cleaned: ws.append([r[h] for h in hdr])
wb.save('data/assoc_contacts.xlsx')
with io.open('data/assoc_contacts.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f); w.writerow(hdr)
    for r in cleaned: w.writerow([r[h] for h in hdr])
print('saved assoc_contacts.xlsx/csv',len(cleaned),'x')
from collections import Counter
print('xsourcexx:',Counter(r['source'] for r in cleaned))
for r in cleaned[:10]: print('  ',r['companyxx'][:50],'|',r['phone'])
