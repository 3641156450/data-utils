#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""x hkmma xxxxxxx，xxcompanyx+phone。"""
import re, sys, requests, json
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup
sys.stdout.reconfigure(encoding="utf-8")
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0 Safari/537.36"}
ids=json.load(open('data/assoc_hkkp_hkmma.json',encoding='utf-8'))['hkmma_ids']
TEL=re.compile(r'(?:\(852\)\s*)?([2-9]\d{3})[\s\-]?(\d{4})')
NAME=re.compile(r"([A-Z][A-Za-z0-9&.,'\(\)\- ]{4,90}?(?:LIMITED|LTD\.?|COMPANY|CO\.?|FACTORY|INDUSTRIES|MANUFACTORY|WORKS|ENTERPRISES|xx|ltdcompany|mfgx|xxx))")

def fetch(id):
    try:
        r=requests.get('https://www.hkmma.org.example/co-detail.php?id='+str(id),headers=UA,timeout=15)
        r.encoding='utf-8'
        soup=BeautifulSoup(r.text,'lxml')
        for x in soup(['script','style']): x.decompose()
        t=re.sub(r'\s+',' ',soup.get_text(' ',strip=True))
        return id,t
    except Exception:
        return id,''

out=[]
with ThreadPoolExecutor(max_workers=12) as ex:
    futs=[ex.submit(fetch,i) for i in ids]
    for f in as_completed(futs):
        id,t=f.result()
        if not t: continue
#
        seg=''
        m=re.search(r'(?:xx|Z)\s+(.{5,120}?)\s*Membership\s*No',t)
        if m: seg=m.group(1).strip()
        else:
            m2=NAME.search(t[:400]); seg=m2.group(1).strip() if m2 else ''
#
        tels=[]
        for m in re.finditer(r'(?:\(852\)\s*|phone\s*[:：]?\s*)([2-9]\d{3})[\s\-]?(\d{4})(?!\d)',t):
            tels.append(m.group(1)+m.group(2))
        tels=[x for x in tels if x[0] in '23569' and not x.startswith('20')]
#
        seen=set(); tels=[x for x in tels if not (x in seen or seen.add(x))]
        if seg and tels and len(seg)>3:
            out.append({'name':seg,'tel':tels[0],'source':'hkmma','category':'xxmfg'})

print('hkmma xx:',len(out),'/',len(ids))
for x in out[:8]: print('  ',x['name'][:55],'|',x['tel'])
json.dump(out,open('data/assoc_hkmma.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('saved')
