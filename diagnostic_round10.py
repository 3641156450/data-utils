# -*- coding: utf-8 -*-
"""第10轮独立诊断：只读扫描，输出此前未系统覆盖的维度可疑项。"""
import re, io, sys, collections
import openpyxl

sys.stdout.reconfigure(encoding='utf-8')
XLSX = 'data/hk_contacts.xlsx'
wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
ws = wb['contacts']
rows = list(ws.iter_rows(values_only=True))
hdr = rows[0]
data = [dict(zip(hdr, r)) for r in rows[1:] if any(c is not None and str(c).strip() != '' for c in r)]
print('TOTAL', len(data))

# A. 邮箱列
emails = [d for d in data if d.get('邮箱') not in (None, '')]
print('\n=== A. 邮箱非空 ===', len(emails))
for d in emails[:30]:
    print(' ', d['公司名称'], '|', d['邮箱'])

# B. 来源链接分布
srcs = collections.Counter(d['来源链接'] for d in data)
print('\n=== B. 来源链接唯一值 ===', len(srcs))
for k, v in srcs.most_common(30):
    print(' ', v, k)

# C. 号码类型 vs 首位
def digits(t): return re.sub(r'\D', '', str(t or '').replace('+852', ''))
bad_type = []
pref = collections.Counter()
for d in data:
    dg = digits(d['电话'])
    pref[dg[:1]] += 1
    first = dg[0] if dg else ''
    typ = d['号码类型']
    expect = 'mobile' if first in '456789' else ('landline' if first in '23' else '??')
    if typ != expect:
        bad_type.append((d['公司名称'], d['电话'], typ, expect, dg[:2]))
print('\n=== C. 号码类型不一致 ===', len(bad_type))
for x in bad_type[:40]: print(' ', x)
print(' 首位分布:', dict(sorted(pref.items())))

# D. 电话位数/非法
bad_len = [(d['公司名称'], d['电话'], len(digits(d['电话']))) for d in data if len(digits(d['电话'])) != 8]
print('\n=== D. 电话位数!=8 ===', len(bad_len))
for x in bad_len[:40]: print(' ', x)

# E. 同电话多公司
bytel = collections.defaultdict(list)
for d in data:
    bytel[digits(d['电话'])].append(d['公司名称'])
dup_tel = {k: v for k, v in bytel.items() if len(v) > 1}
print('\n=== E. 同电话多公司 ===', len(dup_tel))
for k, v in list(dup_tel.items())[:60]:
    print(' ', k, '->', v)

# F. 可疑行业/机构关键词（此前词表可能未覆盖）
KW = {
 '秘书/会计/审计':['secretary','secretarial','accounting','accountant','audit','bookkeeping','company formation','incorporation'],
 '咨询/顾问':['consulting','consultant','advisory','adviser'],
 '地产/物业':['property','real estate','realty','estate agent','land development'],
 '保险/证券/银行/基金':['insurance','securities','stockbroker','banking','asset management','fund management','venture capital'],
 '协会/商会/工会':['association','assn','chamber of commerce','federation','society','union','council'],
 '政府/法定机构':['government','department','bureau','authority','commission','legislative','district council','hksar'],
 '教育':['university','college','school','academy','institute of education'],
 '医疗':['hospital','clinic','medical','pharmacy','dental','healthcare'],
 '法律':['law firm','lawyer','solicitor','barrister','legal'],
 '宗教':['church','temple','cathedral','ministry','gospel'],
 '物流/贸易(实业边界)':['trading','trade co','import export','forwarding','logistics'],
}
for cat, words in KW.items():
    hits = []
    for d in data:
        n = (d['公司名称'] or '').lower()
        for w in words:
            if w in n:
                hits.append((d['公司名称'], d['电话'], w))
                break
    print(f'\n=== F[{cat}] ===', len(hits))
    for h in hits[:40]: print(' ', h)

# G. 公司名异常
bad_name = []
for d in data:
    n = str(d['公司名称'] or '')
    if len(n.strip()) <= 2 or re.search(r'https?://|@|\+852|\d{4}\s?\d{4}', n):
        bad_name.append((n, d['电话']))
print('\n=== G. 公司名异常 ===', len(bad_name))
for x in bad_name[:40]: print(' ', x)

# H. 隐藏字符（零宽/控制/全角空格）
hidden = []
for d in data:
    n = str(d['公司名称'] or '')
    if re.search(r'[\u200b-\u200f\u2060\ufeff\u00a0\u3000\x00-\x1f]', n):
        hidden.append((repr(n), d['电话']))
print('\n=== H. 隐藏字符 ===', len(hidden))
for x in hidden[:40]: print(' ', x)
