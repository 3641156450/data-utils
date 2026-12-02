# -*- coding: utf-8 -*-
"""第12轮：HR排除清单逐项深扫 + 非实业实体识别（只读）"""
import openpyxl, re, collections, sys
sys.stdout.reconfigure(encoding='utf-8')

wb = openpyxl.load_workbook('data/hk_contacts.xlsx', read_only=True, data_only=True)
rows = [r for r in wb['contacts'].iter_rows(values_only=True)][1:]
wb.close()
rows = [r for r in rows if any(c is not None and str(c).strip() for c in r)]
print('总数:', len(rows))

# HR 明确排除但此前未系统扫过的类目
GROUPS = {
 '秘书公司/公司注册': ['secretary','secretarial','company formation','incorporation','company registry',
        'business centre','business center','registered office','virtual office','company secretary',
        '秘書','秘书','公司秘書','公司秘书','註冊公司','注册公司','公司註冊','公司注册','商業中心','商务中心'],
 '会计/审计/税务': ['accountant','accounting','audit','auditing','auditors','cpa','certified public',
        'taxation','tax advisor','bookkeeping','會計','会计','審計','审计','稅務','税务','核數','核数'],
 '咨询/顾问/管理咨询': ['consulting','consultancy','consultant','advisory services','management consulting',
        'business consulting','顧問','顾问','咨詢','咨询'],
 '人力/招聘/劳务': ['employment agency','recruitment','manpower','staffing','human resources',' labour service',
        '人力','招聘','勞務','劳务','職業介紹','职业介绍'],
 '物业/地产/楼宇': ['property management','real estate','estate agent','property agency','property development',
        '物業','物业','地產','地产','樓宇','楼宇'],
 '协会/商会/工会/机构': ['association','chamber of commerce','society','trade union','labor union',
        'federation','council','committee','institute','協會','协会','商會','商会','工會','工会','聯合會','联合会','理事會','理事会'],
 '宗教细分': ['church','temple','monastery','chapel','mosque','synagogue','gospel','christian',
        'buddhist','taoist','religious','mission','seminary','教堂','教會','教会','寺廟','寺庙','道觀','道观','廟','庙','福音','佛','基督','回教','清真'],
 '慈善/基金会/信托': ['charity','charitable','foundation','-endowment','trust company','trustee',
        '慈善','基金會','基金会','信托','信託'],
 '旅游/餐饮/酒店(非实业)': ['travel agency','tourism','hotel','restaurant','catering','cafe','coffee shop',
        '旅行社','酒店','餐廳','餐厅','飲食','饮食','旅游','旅遊'],
}
for g, kws in GROUPS.items():
    hits = []
    seen = set()
    for r in rows:
        name = str(r[0] or '')
        nl = name.lower()
        for kw in kws:
            if kw in nl:
                key = (str(r[0]), str(r[1]))
                if key not in seen:
                    seen.add(key)
                    hits.append((name, str(r[1]), kw))
                break
    print(f'\n===== {g}: {len(hits)} =====')
    for n, p, kw in hits[:60]:
        print(f'   [{kw}] {n} | {p}')
    if len(hits) > 60:
        print(f'   ... 还有 {len(hits)-60} 条')

# 非公司实体识别：公司名不含任何企业后缀
SUFFIX = ['ltd','limited','co','company','corp','corporation','inc','ft','fty','factory','mfy','mfgy',
          'manufactory','ind','industrial','industry','ent','enterprise','trading','trade','service','serv',
          'works','workshop','store','shop','center','centre','group','holdings','international','solution',
          'system','technology','tech','engineering','engrg','constn','construction']
noncorp = []
for r in rows:
    name = str(r[0] or '')
    nl = name.lower()
    toks = re.findall(r'[a-z]+', nl)
    if not any(t in SUFFIX for t in toks) and not re.search(r'[\u4e00-\u9fff]', name):
        noncorp.append((name, str(r[1])))
print(f'\n===== 疑似非公司实体(无企业后缀/纯英文): {len(noncorp)} =====')
for n, p in noncorp[:80]:
    print('   ', n, '|', p)

print('\n=== 扫描完成 ===')
