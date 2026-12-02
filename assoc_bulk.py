#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""批量抓取+解析香港实业协会名录。curl抓页(绕SSL) + 通用文本解析。输出 assoc_all.json。"""
import re, sys, html, json, os, subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
sys.stdout.reconfigure(encoding="utf-8")

# 协会名录URL池（均不在HR排除清单；chamber.org.hk/yp等排除的不含）
URLS={
 'hkfootwear':'https://www.hkfootwear.org/index.php/members/index',
 'hkmdc':'https://hkmdc.org.hk/tc/member_directory.php',
 'hkwatch':'https://www.hkwatch.org/member.php',
 'hksfs':'http://www.hksfs.org.hk/inf/28052/公司會員',
 'hkleather':'http://www.leatherassn.com/member_chi.php',
 'hkccma':'https://www.hkccma.net/members',
 'hkoptical':'https://www.hkoptical.org.hk/member_list-tc.html',
 'hkfia':'http://hkfia.infocity.com.hk/directory-tc.php',
 'apei':'https://www.apei.com.hk/member',
 'hkama':'https://hkama.com.hk/en/about/members/',
 'hkiaia':'http://www.hkiaia.org/en/membership/member-list/',
 'hkff':'http://www.hkff.org/members.php?lang=3',
 'hktahk':'https://www.hktahk.com/members-ch/',
 'hkpswta':'https://hkpswta.com/product-list.php',
 'garment':'https://www.garment.org.hk/en/members/',
 'hkelectroplating':'http://www.hkelectro-plating.com/members/',
 'hkeama':'http://www.hkeama.org/members/',
 'hkeia':'http://www.hkeia.org/members',
 'hkprinters':'https://www.hkprinters.org/members/',
 'tmhk':'http://www.tmhk.net/members/',
 'hkwma':'https://www.hkwma.org/member/',
 'hkbma':'http://www.hkbma.com/members/',
 'hkpca':'https://www.hkpca.org/members/',
 'jewelry':'https://www.jewelry.org.hk/en/members/',
 'hkmdc2':'https://www.basework.com/hkda/web1',
 'hkdie':'https://www.hkdie.org.hk/members/',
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
NAMEKEYS=r'(?:公司名稱|公司名|會員名稱|會員名|Name|Company|公司)'

def parse(h,src,cat):
    tt=clean(h); out=[]
    # 按换行/多空格块切
    blocks=re.split(r'\n+',tt)
    for b in blocks:
        b=b.strip()
        if len(b)<15 or len(b)>800: continue
        tels=[a+bb for a,bb in TEL.findall(b)]
        tels=[x for x in tels if not x.startswith('20')]
        if not tels: continue
        # 名称：取电话前的部分，或整行开头的公司名
        pre=b[:re.search(re.escape(tels[0]),b).start()] if tels[0] in b else b[:100]
        m=re.search(r'(?:'+NAMEKEYS+r')\s*[:：]?\s*([^\s].{2,80}?)(?:\s+Tel|\s+電話|\s+地址|\s+Address|$)',pre,re.I)
        name=m.group(1).strip(' :：,，-') if m else pre.strip(' :：,，-，')[:80]
        name=re.sub(r'^(會員|公司|名稱|Name|Company)\s*[:：]?','',name,flags=re.I).strip()
        if len(name)<3 or len(name)>100: continue
        if re.match(r'^[\d\s\-\.]+$',name): continue
        out.append((name,tels[0],src,cat))
    return out

CATS={'hkfootwear':'鞋業','hkmdc':'模具','hkwatch':'鐘錶','hksfs':'表面處理','hkleather':'皮業',
 'hkccma':'關鍵零件','hkoptical':'眼鏡','hkfia':'傢俬','apei':'攝影器材','hkama':'建築材料',
 'hkiaia':'室內設計','hkff':'食品','hktahk':'洋服','hkpswta':'水喉潔具','garment':'製衣',
 'hkelectroplating':'電鍍','hkeama':'電器製造','hkeia':'電子','hkprinters':'印刷','tmhk':'玩具',
 'hkwma':'鐘錶','hkbma':'製刷','hkpca':'線路板','jewelry':'珠寶','hkmdc2':'壓鑄','hkdie':'壓鑄','hkplastics':'塑膠'}

# 抓页
print('抓取中...')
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
        print(f'{k:<18} {code} {size} (跳过)'); continue
    h=open(p,encoding='utf-8',errors='ignore').read()
    recs=parse(h,k,CATS.get(k,'實業'))
    # 去重
    seen=set(); uniq=[]
    for n,t,s,c in recs:
        key=re.sub(r'\s+','',n)+'|'+t
        if key not in seen: seen.add(key); uniq.append({'name':n,'tel':t,'source':s,'category':c})
    allrecs.extend(uniq)
    print(f'{k:<18} {code} {size//1024}KB -> {len(uniq)} 条')

print('\n总计:',len(allrecs),'条')
json.dump(allrecs,open('data/assoc_all.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
for x in allrecs[:15]: print('  ',x['source'],x['name'][:45],'|',x['tel'])
