#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合并已采集的协会实业数据，清洗+去重+HR规则过滤，输出 assoc_contacts.xlsx/csv。"""
import re, sys, json, csv, io, os
import openpyxl
sys.stdout.reconfigure(encoding="utf-8")

recs=[]
# hkkp + hkmma ids from earlier
d=json.load(open('data/assoc_hkkp_hkmma.json',encoding='utf-8'))
for name,tel in d['hkkp']:
    recs.append({'name':name,'tel':tel,'source':'hkkp','category':'塑膠製造'})
# hkmma
recs+=json.load(open('data/assoc_hkmma.json',encoding='utf-8'))
# hktahk / hkiaia from assoc_all
allrecs=json.load(open('data/assoc_all.json',encoding='utf-8'))
for r in allrecs:
    if r['source'] in ('hktahk','hkiaia'):
        recs.append(r)

print('原始合并:',len(recs))

# 清洗
def clean_name(n):
    n=re.sub(r'^(其他|公司會員|A\s|B\s|C\s)','',n.strip())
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
    # HR排除行业/机构：只排除"整条就是机构名"（以机构后缀结尾），不误伤名字里带字的实业公司
    if re.search(r'(協會|商會|公會|總會|聯會|Association|Chamber|Government|Hospital|University|School|Bank|Insurance|Church|教會)$',n,re.I): continue
    k=norm(n)+'|'+t.replace(' ','')
    if k in seen: continue
    seen.add(k)
    cleaned.append({
        '公司名稱':n,
        '電話':'+852 '+t,
        '號碼類型':'固話' if t[0] in '23' else '手機',
        '郵箱':'',
        '數據源':r['source'],
        '來源鏈接':{'hkkp':'https://www.hkkp.org/tc/membership-tc.html',
                  'hkmma':'https://www.hkmma.org.hk/co-list.php',
                  'hktahk':'https://www.hktahk.com/members-ch/',
                  'hkiaia':'http://www.hkiaia.org/en/membership/member-list/'}.get(r['source'],''),
        '類別':r['category'],
    })

print('清洗去重后:',len(cleaned))
# 导出
wb=openpyxl.Workbook(); ws=wb.active; ws.title='contacts'
hdr=['公司名稱','電話','號碼類型','郵箱','數據源','來源鏈接','類別']
ws.append(hdr)
for r in cleaned: ws.append([r[h] for h in hdr])
wb.save('data/assoc_contacts.xlsx')
with io.open('data/assoc_contacts.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f); w.writerow(hdr)
    for r in cleaned: w.writerow([r[h] for h in hdr])
print('saved assoc_contacts.xlsx/csv',len(cleaned),'条')
from collections import Counter
print('来源分布:',Counter(r['source'] for r in cleaned))
for r in cleaned[:10]: print('  ',r['公司名稱'][:50],'|',r['電話'])
