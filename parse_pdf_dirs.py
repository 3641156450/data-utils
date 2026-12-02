#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""解析行业公会PDF名录(HKSFC螺丝/HKETA电器),提取公司名+香港固话。
输出: data/pdf_assoc_records.json
"""
import re, os, json, io
from pypdf import PdfReader

BASE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(BASE, 'data', 'new_sources')
recs = []

def norm_phone(s):
    s = str(s or '').replace('(852)', '').replace('+852', '').replace('852', '')
    for t in re.findall(r'\d{4}[\s\-]?\d{4}', s):
        p = re.sub(r'\D', '', t)
        if len(p) == 8 and p[0] in '23456789':
            return p
    return ''

def clean(s):
    return re.sub(r'\s+', ' ', str(s or '')).strip()

# HKSFC 螺丝业协会: "COMPANY NAME Address: xxx Tel (Hong Kong):(852)xxxx Email: xxx"
def parse_hksfc():
    txt = ''
    r = PdfReader(os.path.join(D, 'hksfc.pdf'))
    for pg in r.pages:
        txt += pg.extract_text() or ''
    # 按 Tel (Hong Kong) 切块, 公司名在块首(大写英文)
    blocks = re.split(r'(?=Tel\s*\(Hong Kong\))', txt)
    src = '香港螺丝业协会'
    url = 'https://www.hksfc-tsf.com/Data/hksfc-tsf/upload/file/20251030/HKSFC%20Industry%20directory_v3.pdf'
    out = []
    for b in blocks:
        phone = norm_phone(re.search(r'Tel\s*\(Hong Kong\)[:：]?\s*([^\n]*)', b).group(1)) if re.search(r'Tel\s*\(Hong Kong\)', b) else ''
        if not phone:
            continue
        # 公司名: 块开头到 Address: 之前, 取大写英文行
        head = b.split('Address:')[0]
        m = re.search(r'([A-Z][A-Z0-9&.,()\-\' ]{5,70}?(?:LTD|LIMITED|CO\.|COMPANY|MANUFACTORY|FACTORY|INDUSTRIES|CORP))', head)
        if not m:
            m = re.search(r'([A-Z][A-Z0-9&.,()\-\' ]{5,60})', head)
        name = clean(m.group(1)) if m else ''
        em = re.search(r'Email\s*[:：]?\s*(\S+@\S+)', b)
        email = em.group(1) if em else ''
        if name and len(name) >= 5:
            out.append({'company_en': name, 'company_zh': '', 'phone': phone, 'name': name,
                        'address': '', 'email': email, 'source': src, 'source_url': url, 'category': '五金螺丝制造'})
    return out

# HKETA 电器商会: 中文名 英文名 ... Tel: xxxx
def parse_hketa():
    txt = ''
    r = PdfReader(os.path.join(D, 'hketa.pdf'))
    for pg in r.pages:
        txt += pg.extract_text() or ''
    src = '香港电器商会'
    url = 'http://www.hketa.hk/memberlist/2019/06_memeber2.pdf'
    out = []
    # 模式: 中文公司名 英文公司名 联络人 地址 Tel: xxxx Fax: xxxx
    # 按 Tel: 切
    parts = re.split(r'Tel\s*[:：]', txt)
    for i in range(1, len(parts)):
        seg = parts[i]
        phone = norm_phone(seg[:30])
        if not phone:
            continue
        prev = parts[i-1][-300:]
        # 公司名通常在prev末尾: 中文名 + 英文名
        lines = [clean(x) for x in prev.split('\n') if clean(x)]
        en, zh = '', ''
        for ln in reversed(lines[-6:]):
            if re.search(r'[A-Za-z]{3}', ln) and re.search(r'(LTD|LIMITED|CO\.|COMPANY|電器|electric|ENG|MADE|TRADING|廠|公司)', ln, re.I):
                m = re.search(r'^([\u4e00-\u9fff][^\x00-\x7f]{2,40})\s+([A-Z][A-Za-z0-9&.,()\-\' ].+)$', ln)
                if m:
                    zh, en = m.group(1), m.group(2)
                elif re.match(r'^[\u4e00-\u9fff]', ln):
                    zh = ln
                else:
                    en = ln
                break
        name = (en + ' ' + zh).strip() if en and zh else (en or zh)
        if name and len(name) >= 4:
            out.append({'company_en': en, 'company_zh': zh, 'phone': phone, 'name': name,
                        'address': '', 'email': '', 'source': src, 'source_url': url, 'category': '电器制造'})
    return out

try:
    a = parse_hksfc()
    recs.extend(a)
    print('hksfc parsed', len(a))
except Exception as e:
    print('hksfc ERR', e)
try:
    b = parse_hketa()
    recs.extend(b)
    print('hketa parsed', len(b))
except Exception as e:
    print('hketa ERR', e)

# 去重
seen = set(); uniq = []
for r in recs:
    if r['phone'] not in seen:
        seen.add(r['phone']); uniq.append(r)
json.dump(uniq, open(os.path.join(BASE, 'data', 'pdf_assoc_records.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TOTAL pdf records', len(uniq))
for r in uniq[:8]:
    print('  ', r['name'][:50], '|', r['phone'], '|', r['source'])
