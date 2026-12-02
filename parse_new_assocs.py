#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xxxxxxxgovernmentxxassociationxx, xx data/new_assoc_records.json。
xsourcexx .com.rg/.org.example associationxx, xx QA xxxx, xgovernmentx。
"""
import requests, re, json, os, subprocess, io
from bs4 import BeautifulSoup

BASE = os.path.dirname(os.path.abspath(__file__))
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

records = []

def add(en, zh, phone, addr, source, url, category, email=''):
    phones = re.findall(r'\d{4}[\s-]?\d{4}', str(phone or ''))
    if not phones:
        return
    p = re.sub(r'\D', '', phones[0])
    if len(p) != 8 or p[0] not in '23456789':
        return
    en = re.sub(r'\s+', ' ', str(en or '').strip())
    zh = re.sub(r'\s+', ' ', str(zh or '').strip())
    if len(en) < 3 and len(zh) < 3:
        return
    name = (en + ' ' + zh).strip() if en and zh and en.lower() != zh.lower() else (en or zh)
    records.append({
        'company_en': en, 'company_zh': zh, 'phone': p,
        'address': re.sub(r'\s+', ' ', str(addr or '').strip()),
        'source': source, 'source_url': url, 'category': category,
        'email': re.sub(r'\s+', ' ', str(email or '').strip()),
    })

# ---------- 1. HKCBMIA the regionxxxxxassociation (xx) ----------
try:
    for pg in ['18', '12']:
        u = f'https://www.hkcbmia.com.rg/list/{pg}.html'
        r = requests.get(u, headers=H, timeout=30, verify=False)
        s = BeautifulSoup(r.text, 'lxml')
        for tr in s.select('tr'):
            tds = [td.get_text(' ', strip=True) for td in tr.select('td')]
            if len(tds) < 7 or not re.match(r'^\d+$', tds[0]):
                continue
#
            en = tds[1]
            addr = tds[4] if len(tds) > 4 else ''
            email = tds[5] if len(tds) > 5 else ''
            phone = tds[6] if len(tds) > 6 else ''
            add(en, '', phone, addr, 'the regionxxxxxassociation', u, 'xxxxmfg')
        print('hkcbmia page', pg, 'ok, total so far', len(records))
except Exception as e:
    print('hkcbmia ERR', e)

# ---------- 2. HACA/hkgbca the regionxxxcontractorxx (xx) ----------
#
try:
    gbca_pages = [
        ('https://www.hkgbca.com/showroom/model/F0034/templateCustomWebPage.do?webId=1271096570828000276&editCurrentLanguage=1271096570875000277&customWebPageId=1306125680695176117', '205-247'),
        ('https://www.hkgbca.com/showroom/model/F0034/templateCustomWebPage.do?webId=1271096570828000276&editCurrentLanguage=1271096570875000277&customWebPageId=1666403774933953458', '451-500'),
    ]
    for u, seg in gbca_pages:
        r = requests.get(u, headers=H, timeout=30, verify=False)
        txt = BeautifulSoup(r.text, 'lxml').get_text(' ', strip=True)
#
#
        pat = re.compile(r'(\d{3})\s*\*?\s*([\u4e00-\u9fff][^\d]{2,40}?)\s*([A-Z][A-Za-z0-9&.,()\-\' ]{3,80}?)\s*(\d{4})\s*(\d{4})')
        for m in pat.finditer(txt):
            zh = re.sub(r'\s+', ' ', m.group(2)).strip().lstrip('*').strip()
            en = re.sub(r'\s+', ' ', m.group(3)).strip()
            phone = m.group(4) + m.group(5)
            add(en, zh, phone, '', 'the regionxxxcontractorxx', u, 'xxxx')
        print('gbca', seg, 'ok, total so far', len(records))
except Exception as e:
    print('gbca ERR', e)

# ---------- 3. ACRA the regionxxxxassociation ----------
try:
    u = 'http://www.acra.org.example/en/membership'
    r = requests.get(u, headers=H, timeout=30, verify=False)
    s = BeautifulSoup(r.text, 'lxml')
    txt = s.get_text(' ', strip=True)
#
    pat = re.compile(r'([A-Z][A-Za-z0-9&.,()\-\' ]{4,70}?)\s+([\u4e00-\u9fff][^A-Za-z]{2,25}?)\s+(Contracting|Supplier|Manufacturing|Distributor|Servicing)[^0-9]{0,80}?(\d{4})\s?(\d{4})')
    for m in pat.finditer(txt):
        en = re.sub(r'\s+', ' ', m.group(1)).strip()
        zh = re.sub(r'\s+', ' ', m.group(2)).strip()
        add(en, zh, m.group(4) + m.group(5), '', 'the regionxxxxassociation', u, 'xxxxxx')
    print('acra ok, total so far', len(records))
except Exception as e:
    print('acra ERR', e)

out = os.path.join(BASE, 'data', 'new_assoc_records.json')
json.dump(records, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TOTAL new_assoc records:', len(records))
from collections import Counter
for k, v in Counter(r['source'] for r in records).items():
    print('  ', v, k)
