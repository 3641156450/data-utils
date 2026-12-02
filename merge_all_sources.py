#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合并所有已跑通的实业协会数据源，清洗+去重+HR过滤，导出 Excel/CSV。"""
import re, sys, json, csv, io, os, collections
import openpyxl
sys.stdout.reconfigure(encoding="utf-8")

SRCURL={
 'hkkp':'https://www.hkkp.org/tc/membership-tc.html',
 'hkmma':'https://www.hkmma.org.hk/co-list.php',
 'hkoptical':'https://www.hkoptical.org.hk/member_list.html',
 'hkiaia':'http://www.hkiaia.org/en/membership/member-list/',
 'hktahk':'https://www.hktahk.com/members-ch/',
 'hkwatch':'https://www.hkwatch.org/member.php',
 'hkeia':'https://www.hkeia.org/香港電子業名錄',
 'tmhk':'https://www.tmhk.net/membership',
 'hkff':'http://www.hkff.org/members.php?lang=1',
 'hkccma':'https://www.hkccma.net/members',
}
CAT={'hkkp':'塑膠製造','hkmma':'金屬製造','hkoptical':'眼鏡製造','hkiaia':'紡織製衣',
 'hktahk':'洋服製造','hkwatch':'鐘錶製造','hkeia':'電子製造','tmhk':'玩具製造',
 'hkff':'食品製造','hkccma':'關鍵零件'}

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
# assoc_all 里的 hktahk/hkwatch/hkeia/tmhk/hkff/hkccma
for x in json.load(open('data/assoc_all.json',encoding='utf-8')):
    if x['source'] in SRCURL and x['source'] not in ('hkkp','hkmma'):
        recs.append((x['name'],x['tel'],x['source']))
# pwsdal 商号
if os.path.exists('data/assoc_pwsdal.json'):
    for x in json.load(open('data/assoc_pwsdal.json',encoding='utf-8')):
        recs.append((x['name'],x['tel'],'pwsdal'))
# assoc_expand 补充（hkoptical/hkiaia等已在上面，这里只取其他源）
if os.path.exists('data/assoc_expand.json'):
    for x in json.load(open('data/assoc_expand.json',encoding='utf-8')):
        if x['source'] not in SRCURL and x['source']!='hkmma':
            recs.append((x['name'],x['tel'],x['source']))

print('原始:',len(recs),dict(collections.Counter(s for _,_,s in recs)))

def clean_name(n):
    n=re.sub(r'^(其他|公司會員|會員|Name|Company)\s*','',str(n).strip())
    return re.sub(r'\s+',' ',n).strip(' :：,，-')
def clean_tel(t):
    t=re.sub(r'\D','',str(t))
    if len(t)==8 and t[0] in '23569': return t[:4]+' '+t[4:]
    if len(t)==11 and t.startswith('852'): return t[3:7]+' '+t[7:]
    return None
def norm(n): return re.sub(r'[^a-z0-9\u4e00-\u9fff]','',n.lower())

# 机构后缀（HR排除）
ORG_END=re.compile(r'(協會|商會|公會|總會|聯會|訓練局|管理局|發展局|委員會|政府|Association|Chamber|Bureau|Council|Government|University|Institute|Hospital|School|Bank|Insurance|Church)$',re.I)
# 上市/跨国大集团（HR排除）
BIGCO=re.compile(r'dah chong hong|大昌|hutchison|和記|cheung kong|長江|swire|太古|jardine|怡和|sino group|新鴻基|sun hung kai|hang lung|恒隆|mtr|港鐵|cathay|國泰|hsbc|滙豐|bank of east asia|東亞銀行|hang seng|恒生|aia|友邦|ck asset|pccw|電訊盈科|china resources|華潤|sinopec|中石化|petrochina|中石油|cnooc|中海油|lenovo|聯想|huawei|華為|xiaomi|小米|haier|海爾|midea|美的',re.I)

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
        '公司名稱':n,'電話':'+852 '+t,
        '號碼類型':'固話' if t[0] in '23' else '手機',
        '郵箱':'','數據源':src,'來源鏈接':SRCURL.get(src,''),'類別':CAT.get(src,'實業')
    })

print('清洗去重后:',len(cleaned),dict(collections.Counter(r['數據源'] for r in cleaned)))
hdr=['公司名稱','電話','號碼類型','郵箱','數據源','來源鏈接','類別']
wb=openpyxl.Workbook(); ws=wb.active; ws.title='contacts'; ws.append(hdr)
for r in cleaned: ws.append([r[h] for h in hdr])
wb.save('data/assoc_contacts.xlsx')
with io.open('data/assoc_contacts.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f); w.writerow(hdr)
    for r in cleaned: w.writerow([r[h] for h in hdr])
print('saved',len(cleaned),'条 -> data/assoc_contacts.xlsx/.csv')
