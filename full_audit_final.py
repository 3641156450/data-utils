# -*- coding: utf-8 -*-
"""对最终1万条做全维度核对，输出报告。"""
import json, re, csv, os
from collections import Counter

BASE = os.getcwd()
d = json.load(open('data/final_nongov_10000.json', encoding='utf-8'))

def dom(u):
    m = re.search(r'https?://([^/]+)', u or '')
    return m.group(1).lower() if m else '空'

HR = ['bd.gov.hk','emsd.gov.hk','wastereduction.gov.hk','data.gov.hk','fsica.org.hk',
      'hkfemc.org','hksme.org','google.','yp.com.hk','mihuiii','openrice','yelo.hk',
      'partnernet.hktb.com','sourcing.hktdc.com','hktb.com','hktdc.com','tid.gov.hk',
      'chamber.org.hk','cma.org.hk','yellowpage','yellow-pages','mingluji','alibaba',
      'made-in-china','globalsources','1688','tianyan','qcc']

# 排除行业词
EXCL = {
 '医疗': r'pharma|medicine|medic|health|clinic|hospital|dental|biotech|nutrition|diagnostic|中醫|中藥|藥業|醫藥|製藥|藥品|保健|健康|醫院|診所|牙科|生物科技',
 '金融': r'\bfinance|\bfinanc|\bcapital|\bwealth|\bassets?\b|\bfund\b|\bventures?\b|\bwealth\b|insurance|securit|investment|信貸|融資|投資|資產|財富|基金|金融|財務|證券|保險',
 '法律': r'lawyer|legal|solicitor|barrister|attorney|律師|法律',
 '教育': r'school|education|training|university|college|tutorial|academy|gymnastics|ballet|補習|學校|教育|培訓|大學|學院|幼稚|幼兒|舞蹈|體操',
 '宗教': r'church|temple|道教|佛教|教會|寺廟|教堂',
 '秘书': r'secretarial|company registration|秘書|公司註冊',
 '政府协会': r'\bgovernment\b|association|chamber|federation|\bcouncil\b|\bunion\b|\bbureau\b|foundation|\bsociety\b|政府|協會|商會|工會|聯合會|總會|基金會',
 '黄页/B2B': r'yellow|openrice|yp\.com|mihuiii|alibaba|made-in-china|globalsources|黃頁',
}

lines = []
def p(s=''):
    print(s); lines.append(s)

p('='*60)
p('最终1万条 全维度核对报告')
p('='*60)
p(f'总数: {len(d)}')

# 1 来源域名
c = Counter(dom(x['來源鏈接']) for x in d)
p('\n[1] 来源域名分布 (共%d个)' % len(c))
for k,v in c.most_common():
    p(f'   {v:5d}  {k}')

# 2 HR点名命中
hit = [(x['公司名稱'], x['來源鏈接']) for x in d if any(h in dom(x['來源鏈接']) for h in HR)]
p(f'\n[2] HR点名来源命中: {len(hit)} (应0)')
for n,u in hit[:10]: p(f'   {n[:35]} | {u[:55]}')

# 3 电话格式
bad = [x for x in d if not re.fullmatch(r'\+852 [23569]\d{3} \d{4}', x['電話'])]
p(f'\n[3] 电话格式异常: {len(bad)} (应0)')
for x in bad[:8]: p(f'   {x["公司名稱"][:35]} | {x["電話"]}')

# 4 号段
seg = [x for x in d if re.match(r'^[47]', x['電話'].replace('+852 ',''))]
p(f'\n[4] 无效号段(4/7/8开头): {len(seg)} (应0)')

# 5 重复
pc = Counter(x['_rawphone'] for x in d)
ph_dup = sum(v-1 for v in pc.values() if v>1)
cc = Counter(re.sub(r'\s','',x['公司名稱']).lower() for x in d)
co_dup = sum(v-1 for v in cc.values() if v>1)
p(f'\n[5] 电话重复: {ph_dup} (应0) | 公司名重复: {co_dup} (应0)')

# 6 空字段
empty_link = sum(1 for x in d if not x.get('來源鏈接','').strip())
empty_cat = sum(1 for x in d if not x.get('類別','').strip())
empty_name = sum(1 for x in d if not x.get('公司名稱','').strip())
p(f'\n[6] 空链接: {empty_link} | 空类别: {empty_cat} | 空公司名: {empty_name} (均应0)')

# 7 排除行业
p('\n[7] 排除行业扫描(逐条列命中):')
for k,pat in EXCL.items():
    hits = [x['公司名稱'] for x in d if re.search(pat, x['公司名稱'], re.I)]
    p(f'   {k}: {len(hits)}')
    for n in hits[:6]: p(f'       - {n[:55]}')

# 8 Excel/CSV一致性
xlsx = 'data/hk_contacts_final10000.xlsx'
csvp = 'data/hk_contacts_final10000.csv'
rows = list(csv.reader(open(csvp, encoding='utf-8-sig')))
cols = ['公司名稱','電話','號碼類型','郵箱','數據源','來源鏈接','類別']
diff = 0
for i,x in enumerate(d):
    for j,k in enumerate(cols):
        if str(x.get(k,'')) != rows[i+1][j]: diff += 1
p(f'\n[8] Excel存在:{os.path.exists(xlsx)} | CSV行数:{len(rows)} | 数据vsCSV差异: {diff} (应0)')

p('\n' + '='*60)
open('FULL_AUDIT_FINAL.md','w',encoding='utf-8').write('\n'.join(lines))
print('\n报告已保存 FULL_AUDIT_FINAL.md')
