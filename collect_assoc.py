#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xxxxxassociationxxx，xxcompanyx+the regionphone。xx data/assoc_raw.json。xxxxxx。"""
import re, html, sys, json, glob, os
sys.stdout.reconfigure(encoding="utf-8")
from bs4 import BeautifulSoup

#
TEL8=re.compile(r'(?<!\d)(?:852[\s\-]?)?([23569]\d{3})[\s\-]?(\d{4})(?!\d)')

def clean_txt(h):
    t=re.sub(r'<script.*?</script>','',h,flags=re.S|re.I)
    t=re.sub(r'<style.*?</style>','',t,flags=re.S|re.I)
    t=re.sub(r'<[^>]+>',' ',html.unescape(t))
    return re.sub(r'[ \t\xa0]+',' ',t)

def normalize(s):
    s=re.sub(r'\s+','',s)
    return s

records=[]

# ---- hkkp：Company: ... Tel:852-xxxx（xxx362x）----
def parse_hkkp(h):
    tt=clean_txt(h); out=[]
    NAME=re.compile(r'^\s*(.{3,120}?)\s+Rep\.?\s*:',re.I)
    TEL=re.compile(r'Tel\s*:\s*852[-\s]?([\d\s,\-]{8,24})')
    for b in re.split(r'\bCompany\s*:',tt)[1:]:
        nm=NAME.search(b); name=nm.group(1).strip() if nm else ''
        tels=[]
        tm=TEL.search(b)
        if tm:
            for a,bb in TEL8.findall(tm.group(1)): tels.append(a+bb)
        if not tels:
            for a,bb in TEL8.findall(b[:300]): tels.append(a+bb)
        tels=[x for x in tels if x[0] in '23569']
        if name and tels: out.append((name,tels[0],'hkkp','xxmfg'))
    return out

# ---- hkmma：xxxx，xxxxxx id，xxxxx ----
def parse_hkmma_ids(h):
    import string
    ids=set()
    for letter in string.ascii_lowercase+'other':
#
        pass
    return set(re.findall(r'co-detail\.php\?id=(\d+)',h))

# ---- xx：xxxx"companyx + phone"xxxx ----
def parse_generic(h, src, cat):
    tt=clean_txt(h); out=[]
#
    blocks=re.split(r'(?:\n\s*\n|Company\s*:|companyxx\s*[:：]|xxxx\s*[:：])',tt)
    for b in blocks:
        b=b.strip()
        if len(b)<10 or len(b)>1200: continue
        tels=[a+bb for a,bb in TEL8.findall(b)]
        tels=[x for x in tels if x[0] in '23569']
        if not tels: continue
#
#
        m=re.search(r'(.{4,100}?)\s*(?:Tel|phone|Tel\s*:|phone\s*[:：])',b,re.I)
        name=''
        if m: name=m.group(1).strip(' :：,，')
        if not name:
#
            name=re.split(r'\d',b)[0].strip(' :：,，')[:100]
        name=re.sub(r'^(xx|company|xx|Name|Company)\s*[:：]?','',name).strip()
        if len(name)<3 or len(name)>120: continue
        out.append((name,tels[0],src,cat))
    return out

CATS={
 'hkkp':'xxmfg','hkmma':'xxmfg','hkfootwear':'xxmfg','hkmdc':'xxmfg',
 'hkwatch':'xxmfg','hkccma':'xxxxmfg','hkoptical':'xxmfg','hkpswta':'xxxx',
 'garment':'xx','hkfa':'xxmfg','hkleather':'xxmfg','hkmdc2':'xx','hkelectroplating':'xx'
}
for f in sorted(glob.glob('data/assoc/*.html')):
    key=os.path.basename(f).replace('.html','')
    try:
        h=open(f,encoding='utf-8',errors='ignore').read()
    except Exception: continue
    if key=='hkkp':
        recs=parse_hkkp(h)
    elif key=='hkmma':
        recs=[]  # xxxxx
    else:
        recs=parse_generic(h,key,CATS.get(key,'xx'))
#
    seen=set(); uniq=[]
    for n,t,s,c in recs:
        k=normalize(n)+'|'+t
        if k not in seen:
            seen.add(k); uniq.append({'name':n,'tel':t,'source':s,'category':c})
    records.extend(uniq)
    print(f'{key:<18} xx {len(uniq)} x')

print('\nxx:',len(records),'x')
json.dump(records,open('data/assoc_raw.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('saved data/assoc_raw.json')
