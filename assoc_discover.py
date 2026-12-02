#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xxxxassociationxxxxURL：xxx -> xxmember/xxxxx -> xxx -> xxphonexx。xx。"""
import re, sys, html, os, subprocess
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.stdout.reconfigure(encoding="utf-8")
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0 Safari/537.36"

#
HOMES={
 'industryhk':'https://www.industryhk.org/',
 'fmm':'https://www.fmm.org.example/',
 'gs1hk':'https://www.gs1hk.org/',
 'hkelectro':'http://www.hkelectro-plating.com/',
 'hkbma':'http://www.hkbma.com/',
 'hkda':'https://www.basework.com/hkda/web1/',
 'hkeama':'http://www.hkeama.org/',
 'hkeia':'http://www.hkeia.org/',
 'jewelry':'https://www.jewelry.org.example/',
 'hkprinters':'https://www.hkprinters.org/',
 'hkpca':'https://www.hkpca.org/',
 'tmhk':'http://www.tmhk.net/',
 'hkwma':'https://www.hkwma.org/',
 'garment':'https://www.garment.org.example/',
 'hkff':'http://www.hkff.org/',
 'hkama':'https://hkama.com.rg/',
 'hkiaia':'http://www.hkiaia.org/',
 'hktahk':'https://www.hktahk.com/',
 'hkfootwear':'https://www.hkfootwear.org/',
 'hkmdc':'https://hkmdc.org.example/',
 'hkwatch':'https://www.hkwatch.org/',
 'hkleather':'http://www.leatherassn.com/',
 'hkoptical':'https://www.hkoptical.org.example/',
 'hkccma':'https://www.hkccma.net/',
 'hkpswta':'https://hkpswta.com/',
 'hksfs':'http://www.hksfs.org.example/',
 'apei':'https://www.apei.com.rg/',
 'hkfia':'http://hkfia.infocity.com.rg/',
 'hkciea':'https://www.hkciea.org.example/',
 'hkstla':'https://www.hkstla.org/',
 'hkla':'https://www.hkla.org.example/',
 'haffa':'https://www.haffa.com.rg/',
}
os.makedirs('data/assoc_discover',exist_ok=True)
TEL=re.compile(r'(?<!\d)(?:852[\s\-]?)?([23569]\d{3})[\s\-]?(\d{4})(?!\d)')

def curl(url,path,maxtime=20):
    try:
        r=subprocess.run(['curl','-sk','-L','--tlsv1.2','-A',UA,'--max-time',str(maxtime),'-o',path,'-w','%{http_code}',url],
                         capture_output=True,text=True,timeout=maxtime+8)
        return r.stdout.strip(), (os.path.getsize(path) if os.path.exists(path) else 0)
    except Exception: return 'ERR',0

def find_member_links(h,base):
    links=set()
    for m in re.finditer(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>',h,re.S|re.I):
        href=html.unescape(m.group(1)); txt=re.sub(r'<[^>]+>','',m.group(2)).strip()
        hay=(href+' '+txt).lower()
        if any(k in hay for k in ['member','xx','xx','directory','xx','xx','xx','xx','company','company-list']):
            full=urljoin(base,href)
            if urlparse(full).netloc==urlparse(base).netloc or True:
                links.add(full.split('#')[0])
    return list(links)[:8]

def stage1(item):
    k,u=item; p='data/assoc_discover/'+k+'_home.html'
    code,size=curl(u,p)
    if code!='200' or size<1000: return k,code,size,[]
    h=open(p,encoding='utf-8',errors='ignore').read()
    return k,code,size,find_member_links(h,u)

results={}
with ThreadPoolExecutor(max_workers=10) as ex:
    futs=[ex.submit(stage1,it) for it in HOMES.items()]
    for f in as_completed(futs):
        k,code,size,links=f.result(); results[k]=(code,size,links)
        print(f'{k:<14} home {code} {size//1024}KB xxx {len(links)}')

#
print('\n=== xxxxx ===')
import json
member_pages={}
tasks=[]
for k,(code,size,links) in results.items():
    for i,link in enumerate(links):
        tasks.append((k,i,link))
def stage2(t):
    k,i,link=t; p='data/assoc_discover/'+k+'_m'+str(i)+'.html'
    code,size=curl(link,p,25)
    if code!='200' or size<1500: return k,link,code,size,0
    h=open(p,encoding='utf-8',errors='ignore').read()
    tels=set(a+bb for a,bb in TEL.findall(h)); tels={x for x in tels if not x.startswith('20')}
    return k,link,code,size,len(tels)
with ThreadPoolExecutor(max_workers=12) as ex:
    for f in as_completed([ex.submit(stage2,t) for t in tasks]):
        k,link,code,size,ntel=f.result()
        if ntel>=10:
            print(f'  ★ {k:<12} phone{ntel:>4} {size//1024}KB {link[:70]}')
            member_pages.setdefault(k,[]).append({'url':link,'tels':ntel})
        elif ntel>0:
            print(f'    {k:<12} phone{ntel:>4} {link[:60]}')
json.dump(member_pages,open('data/assoc_member_pages.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('\nxdataxassociation:',len(member_pages))
