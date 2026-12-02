# -*- coding: utf-8 -*-
"""xxxx: xx ban_rules, xxxxxxxxxxxxxxx
xx: python blind_audit_20261126.py [xlsxxx]
"""
import re, sys, json
import openpyxl

WB = sys.argv[1] if len(sys.argv) > 1 else r'<DESKTOP_DIR>\rg_contacts_deliver_60000.xlsx'

#
GROUPS = {
 'medical': [r'hospital', r'doctor', r'doctor', r'clinic', r'clinic', r'dentist', r'xx', r'xmed', r'xx',
        r'xx', r'xx', r'medaffairs', r'clinic', r'hospital', r'dental', r'medical',
        r'healthcare', r'pharmacy', r'pharmacy', r'medx', r'xx', r'xmed', r'vet\b',
        r'xxxx', r'xmed', r'nursing home', r'xxx', r'xxx'],
 'law': [r'lawyer', r'lawyer', r'lawyerxxx', r'law', r'solicitor', r'lawyer',
        r'law firm', r'\blegal\b', r'attorney', r'barrister', r'court'],
 'education': [r'xx', r'xx', r'xx', r'xx', r'school', r'school', r'kindergarten', r'xxx',
        r'xxx', r'xx', r'xx', r'college', r'college', r'university', r'university', r'educationxx',
        r'xx', r'xx', r'xx', r'xx', r'nursery', r'kindergarten', r'school',
        r'college', r'academy', r'tutorial', r'education', r'university',
        r'xx', r'xx', r'xx', r'trainingxx', r'trainingxx', r'xx', r'xx'],
 'association': [r'association', r'association', r'xx', r'xx', r'xx', r'xx', r'xx', r'xx',
        r'xx', r'xx', r'charity', r'xx', r'fundx', r'fundx', r'xx',
        r'association', r'xx', r'xxx'],
 'religion': [r'church', r'church', r'church', r'xx', r'xxx', r'xxx', r'church',
        r'temple', r'monastery', r'xx', r'xx', r'xx', r'xx', r'x', r'x',
        r'xxx', r'xxx', r'xxx', r'xx', r'xxx', r'xxx'],
 'parking': [r'parking', r'parking', r'xx', r'parking', r'carpark', r'car park', r'xxxx'],
 'finance': [r'bank', r'bank', r'finance', r'securities', r'securities', r'xx', r'xx', r'xx',
        r'xx', r'xx', r'xx', r'financeco', r'financeco', r'insurance', r'insurance',
        r'\bbank\b', r'finance', r'securities', r'insurance', r'forex', r'loan',
        r'xx', r'mortgage', r'\bcredit\b', r'xx', r'xx', r'xx'],
 'xxx': [r'xxx', r'xxx', r'xxx', r'xxx', r'\bKFC\b', r'xxx', r'xxx',
        r'Starbucks', r'7-ELEVEN', r'7-11', r'xxx', r'Delifrance', r'Genki',
        r'Jollibee', r'Maxim', r'xx', r'xx', r'xxx', r'xxx', r'Subway',
        r'Pizza Hut', r'xxx', r'McDonald', r'Pacific Coffee', r'H&M', r'\bZARA\b',
        r'UNIQLO', r'xxx', r'Mannings', r'xx', r'xxx', r'Watsons', r'xx',
        r'Wellcome', r'xx', r'ParknShop', r'HKTVmall'],
 'secretarycompany': [r'secretary', r'secretary', r'secretaria', r'companyxx', r'companyxx',
        r'company registration', r'corporate service', r'enterprisexaffairs', r'enterprisexx',
        r'accountant', r'accountant', r'\bCPA\b', r'accounting firm', r'xx', r'xx'],
 'governmentxx': [r'government', r'legco', r'legco', r'councillor', r'councillor', r'xxx', r'xxx',
        r'civilaffairs', r'xaffairs', r'xx', r'xxxaffairs', r'xaffairs', r'xx', r'xx', r'xx',
        r'postx', r'xx', r'xxxx', r'xx', r'\bcourt\b', r'\bhouse\b'],
 'listed': [r'holdingco', r'xx', r'xx', r'\bHSBC\b', r'xxbank', r'xxbank',
        r'xxbank', r'xxxx', r'xxx', r'xxxx', r'xxxx', r'xx',
        r'\bxx\b', r'xxxx', r'Hang Seng', r'Bank of China', r'SEHK',
        r'xxx', r'HKEX', r'publicco'],
 'xsourcexx': [r'yp\.com\.rg', r'yellowpages', r'siteG', r'siteH', r'tdctrade',
        r'xxx', r'xchamber', r'xchamber', r'yellowpages', r'yellowpages'],
}

rows = []
wb = openpyxl.load_workbook(WB, read_only=True)
ws = wb[wb.sheetnames[0]]
header = None
for i, row in enumerate(ws.iter_rows(values_only=True)):
    if i == 0:
        header = list(row)
        continue
    d = {header[j]: ('' if v is None else str(v).strip()) for j, v in enumerate(row[:len(header)])}
    rows.append(d)
wb.close()
print('xxx:', len(rows))

hits = {}
for gname, pats in GROUPS.items():
    lst = []
    for idx, r in enumerate(rows):
        text = r['companyxx'] + ' || ' + r['xsourcexx'] + ' || ' + r['xx']
        for p in pats:
            m = re.search(p, text, re.I)
            if m:
                lst.append((idx, m.group(0), r))
                break
    hits[gname] = lst
    print(f"{gname:<8} xx {len(lst)}")
    for idx, w, r in lst[:8]:
        print(f"   [{idx}] x={w!r} | {r['companyxx'][:34]} | {r['phone']} | source={r['datasource'][:12]} | x={r['xx'][:14]} | link={r['xsourcexx'][:48]}")

json.dump({g: [[i, w, r['companyxx'], r['phone'], r['xsourcexx']] for i, w, r in v]
           for g, v in hits.items()},
          open('data/blind_audit_20261126.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('xx data/blind_audit_20261126.json')
