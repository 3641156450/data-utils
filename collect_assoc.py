#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一解析各协会名录页，提取公司名+香港电话。输出 data/assoc_raw.json。只读网页存档。"""
import re, html, sys, json, glob, os
sys.stdout.reconfigure(encoding="utf-8")
from bs4 import BeautifulSoup

# 严格香港号码：2/3固话 5/6/9手机，8位；排除8开头转接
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

# ---- hkkp：Company: ... Tel:852-xxxx（已验证362条）----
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
        if name and tels: out.append((name,tels[0],'hkkp','塑膠製造'))
    return out

# ---- hkmma：需详情页，先从列表页拿 id，稍后单独抓 ----
def parse_hkmma_ids(h):
    import string
    ids=set()
    for letter in string.ascii_lowercase+'other':
        # 列表页已单文件，实际需逐个list=抓；这里只从当前文件拿
        pass
    return set(re.findall(r'co-detail\.php\?id=(\d+)',h))

# ---- 通用：文本块中"公司名 + 电话"邻近匹配 ----
def parse_generic(h, src, cat):
    tt=clean_txt(h); out=[]
    # 按常见分隔切块
    blocks=re.split(r'(?:\n\s*\n|Company\s*:|公司名稱\s*[:：]|會員名稱\s*[:：])',tt)
    for b in blocks:
        b=b.strip()
        if len(b)<10 or len(b)>1200: continue
        tels=[a+bb for a,bb in TEL8.findall(b)]
        tels=[x for x in tels if x[0] in '23569']
        if not tels: continue
        # 取电话前最近的中文/英文公司名片段
        # 找 "Tel/電話/Tel:" 之前的文字作为名称
        m=re.search(r'(.{4,100}?)\s*(?:Tel|電話|Tel\s*:|電話\s*[:：])',b,re.I)
        name=''
        if m: name=m.group(1).strip(' :：,，')
        if not name:
            # 取开头到第一个数字串
            name=re.split(r'\d',b)[0].strip(' :：,，')[:100]
        name=re.sub(r'^(會員|公司|名稱|Name|Company)\s*[:：]?','',name).strip()
        if len(name)<3 or len(name)>120: continue
        out.append((name,tels[0],src,cat))
    return out

CATS={
 'hkkp':'塑膠製造','hkmma':'金屬製造','hkfootwear':'鞋業製造','hkmdc':'模具製造',
 'hkwatch':'鐘錶製造','hkccma':'關鍵零件製造','hkoptical':'眼鏡製造','hkpswta':'水喉潔具',
 'garment':'製衣','hkfa':'傢俬製造','hkleather':'皮業製造','hkmdc2':'壓鑄','hkelectroplating':'電鍍'
}
for f in sorted(glob.glob('data/assoc/*.html')):
    key=os.path.basename(f).replace('.html','')
    try:
        h=open(f,encoding='utf-8',errors='ignore').read()
    except Exception: continue
    if key=='hkkp':
        recs=parse_hkkp(h)
    elif key=='hkmma':
        recs=[]  # 详情另处理
    else:
        recs=parse_generic(h,key,CATS.get(key,'實業'))
    # 去重
    seen=set(); uniq=[]
    for n,t,s,c in recs:
        k=normalize(n)+'|'+t
        if k not in seen:
            seen.add(k); uniq.append({'name':n,'tel':t,'source':s,'category':c})
    records.extend(uniq)
    print(f'{key:<18} 提取 {len(uniq)} 条')

print('\n总计:',len(records),'条')
json.dump(records,open('data/assoc_raw.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('saved data/assoc_raw.json')
