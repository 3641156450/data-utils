#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取协会详情页(hkleather/hkfootwear等)，提取公司名+电话。"""
import re, sys, html, os, subprocess, json
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.stdout.reconfigure(encoding="utf-8")
TEL=re.compile(r'(?<!\d)(?:852[\s\-]?)?([23569]\d{3})[\s\-]?(\d{4})(?!\d)')
ORG=re.compile(r'(協會|商會|公會|總會|Association|Chamber|Ltd\.?$|Limited$)',re.I)

def curl(url):
    try:
        r=subprocess.run(['curl','-sk','-L','--tlsv1.2','-A','Mozilla/5.0','--max-time','18',url],
                         capture_output=True,text=True,timeout=25)
        return r.stdout
    except Exception: return ''

def extract(h,src,cat):
    # 去脚本样式
    t=re.sub(r'<script.*?</script>','',h,flags=re.S|re.I)
    t=re.sub(r'<style.*?</style>','',t,flags=re.S|re.I)
    txt=html.unescape(re.sub(r'<[^>]+>',' ',t))
    txt=re.sub(r'[ \t\xa0]+',' ',txt)
    tels=[a+bb for a,bb in TEL.findall(txt)]
    tels=[x for x in tels if not x.startswith('20')]
    # 公司名：找"公司名稱/商號/會員名稱/Name/Company"后到Tel前的文字，或标题
    name=''
    m=re.search(r'(?:公司名稱|商號|會員名稱|公司名|Name|Company)\s*[:：]?\s*([^\n]{3,90}?)\s*(?:Tel|電話|Address|地址|Fax)',txt,re.I)
    if m: name=m.group(1).strip()
    if not name:
        # 中文公司名（含"有限公司/廠/實業"）
        m=re.search(r'([\u4e00-\u9fff()（）A-Za-z0-9&\s]{4,60}(?:有限公司|製品廠|製造廠|實業公司|工廠|公司))',txt)
        if m: name=m.group(1).strip()
    if not name: return None
    name=re.sub(r'\s+',' ',name).strip(' :：,，-')
    if not (3<len(name)<100) or ORG.search(name): return None
    if not tels: return None
    return {'name':name,'tel':tels[0][:4]+' '+tels[0][4:],'source':src,'category':cat}

tasks=[]
# hkleather
h=open('data/assoc_pages/hkleather.html',encoding='utf-8',errors='ignore').read()
for u in set(re.findall(r'href=["\'](memberdetail_chi\.php\?id=\d+[^"\']*)["\']',h)):
    tasks.append(('hkleather','http://www.leatherassn.com/'+u,'皮業'))
# hkfootwear
h=open('data/assoc_pages/hkfootwear.html',encoding='utf-8',errors='ignore').read()
for u in set(re.findall(r'href=["\'](https://www\.hkfootwear\.org/index\.php/members/\d+)["\']',h)):
    tasks.append(('hkfootwear',u,'鞋業'))

print('详情页任务:',len(tasks))
out=[]
def work(t):
    src,u,cat=t; h=curl(u)
    if len(h)<500: return None
    return extract(h,src,cat)
with ThreadPoolExecutor(max_workers=12) as ex:
    for f in as_completed([ex.submit(work,t) for t in tasks]):
        r=f.result()
        if r: out.append(r)
# 去重
seen=set(); u=[]
for x in out:
    k=re.sub(r'\s','',x['name'])+x['tel']
    if k not in seen: seen.add(k); u.append(x)
print('提取:',len(u))
from collections import Counter
print(dict(Counter(x['source'] for x in u)))
for x in u[:10]: print('  ',x['name'][:50],'|',x['tel'])
json.dump(u,open('data/assoc_details.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
