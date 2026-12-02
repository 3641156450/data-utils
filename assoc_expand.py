#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""扩量：对协会名录页用三种通用解析器(静态文本/JS m.push/WP目录)提取公司名+电话。"""
import re, sys, html, json, os, glob
sys.stdout.reconfigure(encoding="utf-8")

TEL=re.compile(r'(?<!\d)(?:852[\s\-]?)?([23569]\d{3})[\s\-]?(\d{4})(?!\d)')
ORG_END=re.compile(r'(協會|商會|公會|總會|聯會|訓練局|管理局|委員會|政府|Association|Chamber|Bureau|Council|Government|University|Hospital|School|Bank|Insurance|Church|Ltd\.?$)',re.I)

def valid(t): return len(t)==8 and t[0] in '23569' and not t.startswith('20')

def parse_js_push(h):
    """JS m.push("id","en","zh",...,"Tel: (852)xxxx",...)"""
    out=[]
    for m in re.finditer(r'(?:m|members?|arr|data)\.push\s*\(\s*["\']([^"\']*)["\']\s*,\s*["\']([^"\']*)["\']\s*,\s*["\']([^"\']*)["\']',h,re.I):
        en,zh=m.group(2),m.group(3)
        seg=h[m.start():m.start()+500]
        tm=re.search(r'Tel\s*[:：]?\s*\(?852\)?[\s\-]?([\d\s\-]{8,12})',seg,re.I)
        if tm:
            t=re.sub(r'\D','',tm.group(1))[:8]
            if valid(t):
                name=(en+' '+zh).strip()
                if 3<len(name)<120: out.append((name,t))
    return out

def parse_wp_dir(h):
    """WordPress 目录插件: <p>公司名<br/>Tel: xxxx"""
    out=[]
    for m in re.finditer(r'<p>\s*([^<>\n]{2,90}?)\s*<br\s*/?>\s*Tel\s*[:：]?\s*\(?852\)?[\s\-]?(\d{4})\s*(\d{4})',h,re.S|re.I):
        name=html.unescape(re.sub(r'<[^>]+>','',m.group(1))).strip()
        t=m.group(2)+m.group(3)
        if 2<len(name)<90 and valid(t): out.append((name,t))
    return out

def parse_static(h):
    """静态文本: Company: xxx Tel:852-xxxx 或 公司名<Tel>"""
    t=re.sub(r'<script.*?</script>','',h,flags=re.S|re.I)
    t=re.sub(r'<style.*?</style>','',t,flags=re.S|re.I)
    tt=re.sub(r'[ \t\xa0]+',' ',html.unescape(re.sub(r'<[^>]+>',' ',t)))
    out=[]
    # 模式1: Company: ... Tel:
    NAME=re.compile(r'^\s*(.{3,120}?)\s+(?:Rep\.?|Tel\s*:|地址|Address)\s*:',re.I)
    for b in re.split(r'\bCompany\s*:',tt)[1:]:
        nm=NAME.search(b); name=nm.group(1).strip() if nm else ''
        tm=re.search(r'Tel\s*:\s*\(?852\)?[\s\-]?([\d\s,\-]{8,20})',b,re.I)
        if tm:
            for a,bb in TEL.findall(tm.group(1)):
                t=a+bb
                if valid(t) and name and 3<len(name)<120: out.append((name,t)); break
    # 模式2: 每行 公司名 ... 电话
    for line in re.split(r'\n+',tt):
        if len(line)<10 or len(line)>500: continue
        found=[a+bb for a,bb in TEL.findall(line)]
        found=[x for x in found if valid(x)]
        if not found: continue
        name=re.split(r'\s*(?:Tel|電話|Fax|傳真|Address|地址)',line,re.I)[0].strip(' :：,，-')
        name=re.sub(r'^(公司名稱|會員名稱|公司|Name|Company)\s*[:：]?','',name,flags=re.I).strip()
        if 3<len(name)<100 and not re.match(r'^\d',name): out.append((name,found[0]))
    return out

CATMAP={'hkfootwear':'鞋業','hkmdc':'模具','hkwatch':'鐘錶','hksfs':'表面處理','hkleather':'皮業',
 'hkoptical':'眼鏡','hkfia':'傢俬','garment':'製衣','hktahk':'洋服','hkff':'食品','hkccma':'關鍵零件',
 'hkbma':'製刷','hkelectro':'電鍍','hkeama':'電器','hkeia':'電子','hkprinters':'印刷','tmhk':'玩具',
 'hkwma':'鐘錶','hkpca':'線路板','jewelry':'珠寶','industryhk':'工業','fmm':'機械金屬'}

allrecs=[]
for f in sorted(glob.glob('data/assoc_pages/*.html')+glob.glob('data/assoc_discover/*_m*.html')):
    base=os.path.basename(f)
    src=base.split('_')[0].replace('.html','')
    h=open(f,encoding='utf-8',errors='ignore').read()
    recs=parse_js_push(h)+parse_wp_dir(h)+parse_static(h)
    seen=set(); u=[]
    for n,t in recs:
        if ORG_END.search(n): continue
        k=re.sub(r'\s','',n.lower())+'|'+t
        if k in seen: continue
        seen.add(k); u.append({'name':n,'tel':t[:4]+' '+t[4:],'source':src,'category':CATMAP.get(src,'實業')})
    if u: print(f'{src:<14} {len(u):>4} 条  ({base})')
    allrecs.extend(u)

print('\n总提取:',len(allrecs))
json.dump(allrecs,open('data/assoc_expand.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
