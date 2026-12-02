#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xxxxxxxxxxassociationdatasource，clean+xx+HRxx，xx Excel/CSV。"""
import re, sys, json, csv, io, os, collections
import openpyxl
sys.stdout.reconfigure(encoding="utf-8")

SRCURL={
 'hkkp':'https://www.hkkp.org/tc/membership-tc.html',
 'hkmma':'https://www.hkmma.org.example/co-list.php',
 'hkoptical':'https://www.hkoptical.org.example/member_list.html',
 'hkiaia':'http://www.hkiaia.org/en/membership/member-list/',
 'hktahk':'https://www.hktahk.com/members-ch/',
 'hkwatch':'https://www.hkwatch.org/member.php',
 'hkeia':'https://www.hkeia.org/the regionxxxxx',
 'tmhk':'https://www.tmhk.net/membership',
 'hkff':'http://www.hkff.org/members.php?lang=1',
 'hkccma':'https://www.hkccma.net/members',
}
CAT={'hkkp':'xxmfg','hkmma':'xxmfg','hkoptical':'xxmfg','hkiaia':'xxxx',
 'hktahk':'xxmfg','hkwatch':'xxmfg','hkeia':'xxmfg','tmhk':'xxmfg',
 'hkff':'xxmfg','hkccma':'xxxx'}

recs=[]
# hkkp
d=json.load(open('data/assoc_hkkp_hkmma.json',encoding='utf-8'))
for name,tel in d['hkkp']: recs.append((name,tel,'hkkp'))
# hkmma
for x in json.load(open('data/assoc_hkmma.json',encoding='utf-8')):
    recs.append((x['name'],x['tel'],'hkmma'))
# hkoptical
for x in json.load(open('data/assoc_hkoptical.json',encoding='utf-8')):
    recs.append((x['name'],x['tel'],'hkoptical'))
# hkiaia
for x in json.load(open('data/assoc_hkiaia.json',encoding='utf-8')):
    recs.append((x['name'],x['tel'],'hkiaia'))
#
for x in json.load(open('data/assoc_all.json',encoding='utf-8')):
    if x['source'] in SRCURL and x['source'] not in ('hkkp','hkmma'):
        recs.append((x['name'],x['tel'],x['source']))
#
if os.path.exists('data/assoc_pwsdal.json'):
    for x in json.load(open('data/assoc_pwsdal.json',encoding='utf-8')):
        recs.append((x['name'],x['tel'],'pwsdal'))
#
if os.path.exists('data/assoc_expand.json'):
    for x in json.load(open('data/assoc_expand.json',encoding='utf-8')):
        if x['source'] not in SRCURL and x['source']!='hkmma':
            recs.append((x['name'],x['tel'],x['source']))

print('xx:',len(recs),dict(collections.Counter(s for _,_,s in recs)))

def clean_name(n):
    n=re.sub(r'^(xx|companyxx|xx|Name|Company)\s*','',str(n).strip())
    return re.sub(r'\s+',' ',n).strip(' :：,，-')
def clean_tel(t):
    t=re.sub(r'\D','',str(t))
    if len(t)==8 and t[0] in '23569': return t[:4]+' '+t[4:]
    if len(t)==11 and t.startswith('852'): return t[3:7]+' '+t[7:]
    return None
def norm(n): return re.sub(r'[^a-z0-9\u4e00-\u9fff]','',n.lower())

#
ORG_END=re.compile(r'(association|chamber|xx|xx|xx|xxx|xxx|xxx|xxx|government|Association|Chamber|Bureau|Council|Government|University|Institute|Hospital|School|Bank|Insurance|Church)$',re.I)
#
BIGCO=re.compile(r'dah chong hong|xx|hutchison|xx|cheung kong|xx|swire|xx|jardine|xx|sino group|xxx|sun hung kai|hang lung|xx|mtr|xx|cathay|xx|hsbc|xx|bank of east asia|xxbank|hang seng|xx|aia|xx|ck asset|pccw|xxxx|china resources|xx|sinopec|xxx|petrochina|xxx|cnooc|xxx|lenovo|xx|huawei|xx|xiaomi|xx|haier|xx|midea|xx',re.I)

cleaned=[]; seen=set()
for name,tel,src in recs:
    n=clean_name(name); t=clean_tel(tel)
    if not n or len(n)<3 or not t: continue
    if ORG_END.search(n): continue
    if BIGCO.search(n): continue
    k=norm(n)+'|'+t.replace(' ','')
    if k in seen: continue
    seen.add(k)
    cleaned.append({
        'companyxx':n,'phone':'+852 '+t,
        'numberxx':'xx' if t[0] in '23' else 'xx',
        'email':'','datasource':src,'xsourcexx':SRCURL.get(src,''),'xx':CAT.get(src,'xx')
    })

print('cleanxxx:',len(cleaned),dict(collections.Counter(r['datasource'] for r in cleaned)))
hdr=['companyxx','phone','numberxx','email','datasource','xsourcexx','xx']
wb=openpyxl.Workbook(); ws=wb.active; ws.title='contacts'; ws.append(hdr)
for r in cleaned: ws.append([r[h] for h in hdr])
wb.save('data/assoc_contacts.xlsx')
with io.open('data/assoc_contacts.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f); w.writerow(hdr)
    for r in cleaned: w.writerow([r[h] for h in hdr])
print('saved',len(cleaned),'x -> data/assoc_contacts.xlsx/.csv')
