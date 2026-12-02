#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xxxxthe regionxxassociationxxxx：xxx + phonexx + xxxx。xx。"""
import re, sys, requests, html
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.stdout.reconfigure(encoding="utf-8")
UA={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0 Safari/537.36",
    "Accept-Language":"zh-RG,zh;q=0.9,en;q=0.8"}
#
TEL=re.compile(r"(?:852[\s\-]?)?([2-9]\d{3}[\s\-]?\d{4})")
ASSOC=[
 ("hkmma","https://www.hkmma.org.example/co-list.php"),
 ("hkkp","https://hkkp.org/tc/membership-tc.html"),
 ("hkfootwear","https://www.hkfootwear.org/index.php/members/index"),
 ("hkmdc","https://hkmdc.org.example/tc/member_directory.php"),
 ("hkwatch","https://www.hkwatch.org/member.php"),
 ("hkccma","https://www.hkccma.net/members"),
 ("hkoptical","https://www.hkoptical.org.example/member_list-tc.html"),
 ("hkfa","https://www.hkfa.rg/cms/catDetail/40143"),
 ("hkleather","http://www.leatherassn.com/member_chi.php"),
 ("hkpma","http://www.hkpma.com/tc/content.php?wid=91"),
 ("hkeia","https://www.hkeia.org/en/members"),
 ("hkprinters","https://www.hkprinters.org/members/"),
 ("tmhk","https://www.tmhk.net/members/"),
 ("hkwma","https://www.hkwma.org/member/"),
 ("garment","https://www.garment.org.example/members/"),
 ("jewelry","https://www.jewelry.org.example/members/"),
 ("hkbma","https://www.hkbma.com/members/"),
 ("hkpswta","https://hkpswta.com/product-list.php"),
 ("hkmed","https://www.medicaldevice.org.example/en/index.php"),
 ("industryhk","https://www.industryhk.org/members/"),
]
def probe(it):
    n,u=it
    try:
        r=requests.get(u,headers=UA,timeout=18,allow_redirects=True)
        h=html.unescape(r.text)
        tels=set(TEL.findall(h))
#
        detail=len(re.findall(r'(?:member|company|co-detail|com_detail|mem)[^"\']*\.php\?id=',h,re.I))
        pages=len(re.findall(r'(?:start|page|p)=?\d+',h,re.I))
        return n,r.status_code,len(h),len(tels),detail,pages,r.url[:55]
    except Exception as e:
        return n,-1,0,0,0,0,type(e).__name__
res=[]
with ThreadPoolExecutor(max_workers=10) as ex:
    for f in as_completed([ex.submit(probe,it) for it in ASSOC]): res.append(f.result())
res.sort(key=lambda x:-x[3])
print(f"{'association':<12}{'xx':>5}{'xx':>9}{'phone':>6}{'xxx':>7}{'xx':>6}  xxURL")
print('-'*95)
for n,s,l,t,d,p,u in res:
    print(f"{n:<12}{s:>5}{l:>9}{t:>6}{d:>7}{p:>6}  {u}")
