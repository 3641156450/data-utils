#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xxxx+xxthe regionxxassociationxx。curlxx(xSSL) + xxxxxx。xx assoc_all.json。"""
import re, sys, html, json, os, subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.stdout.reconfigure(encoding="utf-8")

#
URLS={
 'hkfootwear':'https://www.hkfootwear.org/index.php/members/index',
 'hkmdc':'https://hkmdc.org.example/tc/member_directory.php',
 'hkwatch':'https://www.hkwatch.org/member.php',
 'hksfs':'http://www.hksfs.org.example/inf/28052/companyxx',
 'hkleather':'http://www.leatherassn.com/member_chi.php',
 'hkccma':'https://www.hkccma.net/members',
 'hkoptical':'https://www.hkoptical.org.example/member_list-tc.html',
 'hkfia':'http://hkfia.infocity.com.rg/directory-tc.php',
 'apei':'https://www.apei.com.rg/member',
 'hkama':'https://hkama.com.rg/en/about/members/',
 'hkiaia':'http://www.hkiaia.org/en/membership/member-list/',
 'hkff':'http://www.hkff.org/members.php?lang=3',
 'hktahk':'https://www.hktahk.com/members-ch/',
 'hkpswta':'https://hkpswta.com/product-list.php',
 'garment':'https://www.garment.org.example/en/members/',
 'hkelectroplating':'http://www.hkelectro-plating.com/members/',
 'hkeama':'http://www.hkeama.org/members/',
 'hkeia':'http://www.hkeia.org/members',
 'hkprinters':'https://www.hkprinters.org/members/',
 'tmhk':'http://www.tmhk.net/members/',
 'hkwma':'https://www.hkwma.org/member/',
 'hkbma':'http://www.hkbma.com/members/',
 'hkpca':'https://www.hkpca.org/members/',
 'jewelry':'https://www.jewelry.org.example/en/members/',
 'hkmdc2':'https://www.basework.com/hkda/web1',
 'hkdie':'https://www.hkdie.org.example/members/',
 'hkplastics':'http://www.hkpma.org/members/',
}
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0 Safari/537.36"
os.makedirs('data/assoc_pages',exist_ok=True)

def curl_get(url,path):
    try:
        r=subprocess.run(['curl','-sk','--tlsv1.2','-A',UA,'--max-time','25','-o',path,'-w','%{http_code}',url],
                         capture_output=True,text=True,timeout=35)
        code=r.stdout.strip()
        size=os.path.getsize(path) if os.path.exists(path) else 0
        return code,size
    except Exception as e:
        return 'ERR',0

def clean(h):
    t=re.sub(r'<script.*?</script>','',h,flags=re.S|re.I)
    t=re.sub(r'<style.*?</style>','',t,flags=re.S|re.I)
    t=re.sub(r'<[^>]+>',' ',html.unescape(t))
    return re.sub(r'[ \t\xa0]+',' ',t)

TEL=re.compile(r'(?<!\d)(?:852[\s\-]?)?([23569]\d{3})[\s\-]?(\d{4})(?!\d)')
NAMEKEYS=r'(?:companyxx|companyx|xxxx|xxx|Name|Company|company)'

def parse(h,src,cat):
    tt=clean(h); out=[]
#
    blocks=re.split(r'\n+',tt)
    for b in blocks:
        b=b.strip()
        if len(b)<15 or len(b)>800: continue
        tels=[a+bb for a,bb in TEL.findall(b)]
        tels=[x for x in tels if not x.startswith('20')]
        if not tels: continue
#
        pre=b[:re.search(re.escape(tels[0]),b).start()] if tels[0] in b else b[:100]
        m=re.search(r'(?:'+NAMEKEYS+r')\s*[:：]?\s*([^\s].{2,80}?)(?:\s+Tel|\s+phone|\s+xx|\s+Address|$)',pre,re.I)
        name=m.group(1).strip(' :：,，-') if m else pre.strip(' :：,，-，')[:80]
        name=re.sub(r'^(xx|company|xx|Name|Company)\s*[:：]?','',name,flags=re.I).strip()
        if len(name)<3 or len(name)>100: continue
        if re.match(r'^[\d\s\-\.]+$',name): continue
        out.append((name,tels[0],src,cat))
    return out

CATS={'hkfootwear':'xx','hkmdc':'xx','hkwatch':'xx','hksfs':'xxxx','hkleather':'xx',
 'hkccma':'xxxx','hkoptical':'xx','hkfia':'xx','apei':'xxxx','hkama':'xxxx',
 'hkiaia':'xxxx','hkff':'xx','hktahk':'xx','hkpswta':'xxxx','garment':'xx',
 'hkelectroplating':'xx','hkeama':'xxmfg','hkeia':'xx','hkprinters':'xx','tmhk':'xx',
 'hkwma':'xx','hkbma':'xx','hkpca':'xxx','jewelry':'xx','hkmdc2':'xx','hkdie':'xx','hkplastics':'xx'}

#
print('xxx...')
results={}
with ThreadPoolExecutor(max_workers=10) as ex:
    futs={ex.submit(curl_get,u,'data/assoc_pages/'+k+'.html'):(k,u) for k,u in URLS.items()}
    for f in as_completed(futs):
        k,u=futs[f]; code,size=f.result(); results[k]=(code,size,u)

allrecs=[]
for k in sorted(URLS):
    code,size,u=results[k]
    p='data/assoc_pages/'+k+'.html'
    if code!='200' or size<2000:
        print(f'{k:<18} {code} {size} (xx)'); continue
    h=open(p,encoding='utf-8',errors='ignore').read()
    recs=parse(h,k,CATS.get(k,'xx'))
#
    seen=set(); uniq=[]
    for n,t,s,c in recs:
        key=re.sub(r'\s+','',n)+'|'+t
        if key not in seen: seen.add(key); uniq.append({'name':n,'tel':t,'source':s,'category':c})
    allrecs.extend(uniq)
    print(f'{k:<18} {code} {size//1024}KB -> {len(uniq)} x')

print('\nxx:',len(allrecs),'x')
json.dump(allrecs,open('data/assoc_all.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
for x in allrecs[:15]: print('  ',x['source'],x['name'][:45],'|',x['tel'])
