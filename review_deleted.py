# -*- coding: utf-8 -*-
"""复查：上一轮删除的41家是否彻底干净 + 上市/机构特征词漏网扫描。"""
import re, sys, collections
import openpyxl
sys.stdout.reconfigure(encoding='utf-8')

def load(p):
    wb=openpyxl.load_workbook(p,read_only=True,data_only=True)
    return [tuple('' if c is None else str(c) for c in r[:6])
            for r in list(wb['contacts'].iter_rows(values_only=True))[1:]
            if any(c is not None and str(c).strip()!='' for c in r)]

before=load('data/hk_contacts.before_hklist.xlsx')
after=load('data/hk_contacts.xlsx')
print('before(before_hklist):',len(before),'after(final):',len(after))

# 用电话做集合差，找出被删记录
bmap={re.sub(r'\D','',r[1]):r[0] for r in before}
amap={re.sub(r'\D','',r[1]):r[0] for r in after}
deleted={k:v for k,v in bmap.items() if k not in amap}
print('DELETED count:',len(deleted))
for k,v in sorted(deleted.items(),key=lambda x:x[1]):
    print('  DEL',v,'|',k)

# 上市/机构特征词扫描当前数据
FEAT=['holdings','holding',' group','group ','international','enterprises',
      'investment','capital','assets','ventures','conglomerate','corporation',
      'public co','listed','securities','asset management','ventures']
pat=re.compile('|'.join(re.escape(w) for w in FEAT))
print('\n=== 上市/机构特征词命中当前数据 ===')
cur=[r for r in after if pat.search(r[0].lower())]
print('count:',len(cur))
for r in cur:
    print('  ',r[0],'|',r[1])
