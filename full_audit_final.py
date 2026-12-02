# -*- coding: utf-8 -*-
"""xxx1xxxxxxxx，xxxx。"""
import json, re, csv, os
from collections import Counter

BASE = os.getcwd()
d = json.load(open('data/final_nongov_10000.json', encoding='utf-8'))

def dom(u):
    m = re.search(r'https?://([^/]+)', u or '')
    return m.group(1).lower() if m else 'x'

QA = ['bd.gov.example','emsd.gov.example','wastereduction.gov.example','opendata.example','fsica.org.example',
      'hkfemc.org','hksme.org','google.','yp.com.rg','mihuiii','siteG','yelo.rg',
      'partnernet.hktb.com','sourcing.siteH.com','hktb.com','siteH.com','tid.gov.example',
      'chamber.org.example','cma.org.example','yellowpage','yellow-pages','mingluji','alibaba',
      'made-in-china','globalsources','1688','tianyan','qcc']

#
EXCL = {
 'medical': r'pharma|medicine|medic|health|clinic|hospital|dental|biotech|nutrition|diagnostic|xmed|xmed|medx|medmed|pharma|medx|xx|xx|hospital|clinic|xx|xxxx',
 'finance': r'\bfinance|\bfinanc|\bcapital|\bwealth|\bassets?\b|\bfund\b|\bventures?\b|\bwealth\b|insurance|securit|investment|credit|xx|investment|xx|xx|fund|finance|xaffairs|securities|insurance',
 'law': r'lawyer|legal|solicitor|barrister|attorney|lawyer|law',
 'education': r'school|education|training|university|college|tutorial|academy|gymnastics|ballet|xx|school|education|training|university|college|xx|xx|xx|xx',
 'religion': r'church|temple|xx|xx|church|temple|church',
 'secretary': r'secretarial|company registration|secretary|companyxx',
 'governmentassociation': r'\bgovernment\b|association|chamber|federation|\bcouncil\b|\bunion\b|\bbureau\b|foundation|\bsociety\b|government|association|chamber|xx|xxx|xx|fundx',
 'yellowpages/B2B': r'yellow|siteG|yp\.com|mihuiii|alibaba|made-in-china|globalsources|yellowpages',
}

lines = []
def p(s=''):
    print(s); lines.append(s)

p('='*60)
p('xx1xx xxxxxxx')
p('='*60)
p(f'xx: {len(d)}')

#
c = Counter(dom(x['xsourcexx']) for x in d)
p('\n[1] xsourcexxxx (x%dx)' % len(c))
for k,v in c.most_common():
    p(f'   {v:5d}  {k}')

#
hit = [(x['companyxx'], x['xsourcexx']) for x in d if any(h in dom(x['xsourcexx']) for h in QA)]
p(f'\n[2] HRxxxsourcexx: {len(hit)} (x0)')
for n,u in hit[:10]: p(f'   {n[:35]} | {u[:55]}')

#
bad = [x for x in d if not re.fullmatch(r'\+852 [23569]\d{3} \d{4}', x['phone'])]
p(f'\n[3] phonexxxx: {len(bad)} (x0)')
for x in bad[:8]: p(f'   {x["companyxx"][:35]} | {x["phone"]}')

#
seg = [x for x in d if re.match(r'^[47]', x['phone'].replace('+852 ',''))]
p(f'\n[4] xxxx(4/7/8xx): {len(seg)} (x0)')

#
pc = Counter(x['_rawphone'] for x in d)
ph_dup = sum(v-1 for v in pc.values() if v>1)
cc = Counter(re.sub(r'\s','',x['companyxx']).lower() for x in d)
co_dup = sum(v-1 for v in cc.values() if v>1)
p(f'\n[5] phonexx: {ph_dup} (x0) | companyxxx: {co_dup} (x0)')

#
empty_link = sum(1 for x in d if not x.get('xsourcexx','').strip())
empty_cat = sum(1 for x in d if not x.get('xx','').strip())
empty_name = sum(1 for x in d if not x.get('companyxx','').strip())
p(f'\n[6] xxx: {empty_link} | xxx: {empty_cat} | xcompanyx: {empty_name} (xx0)')

#
p('\n[7] xxxxxx(xxxxx):')
for k,pat in EXCL.items():
    hits = [x['companyxx'] for x in d if re.search(pat, x['companyxx'], re.I)]
    p(f'   {k}: {len(hits)}')
    for n in hits[:6]: p(f'       - {n[:55]}')

#
xlsx = 'data/rg_contacts_final10000.xlsx'
csvp = 'data/rg_contacts_final10000.csv'
rows = list(csv.reader(open(csvp, encoding='utf-8-sig')))
cols = ['companyxx','phone','numberxx','email','datasource','xsourcexx','xx']
diff = 0
for i,x in enumerate(d):
    for j,k in enumerate(cols):
        if str(x.get(k,'')) != rows[i+1][j]: diff += 1
p(f'\n[8] Excelxx:{os.path.exists(xlsx)} | CSVxx:{len(rows)} | datavsCSVxx: {diff} (x0)')

p('\n' + '='*60)
open('FULL_AUDIT_FINAL.md','w',encoding='utf-8').write('\n'.join(lines))
print('\nxxxxx FULL_AUDIT_FINAL.md')
