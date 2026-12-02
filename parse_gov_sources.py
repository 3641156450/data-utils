#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xx opendata.example governmentxxdataxxxxenterprisexx,xxxxxxxx。
xx: data/gov_records.json  xx {company_en, company_zh, phone, address, source, source_url, category}
"""
import json, csv, re, os

BASE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(BASE, 'data', 'gov_samples')


def norm_phone(raw):
    """xxxxxxxthe regionphonenumber,xxxxxx8xnumberxx。"""
    if not raw:
        return []
    raw = str(raw).replace('\u00a0', ' ').replace('\uff10','0').replace('\uff11','1').replace('\uff12','2').replace('\uff13','3').replace('\uff14','4').replace('\uff15','5').replace('\uff16','6').replace('\uff17','7').replace('\uff18','8').replace('\uff19','9')
    txt = raw.replace('(852)', '').replace('+852', '').replace('852-', '').replace('852 ', '')
    txt = re.sub(r'[^0-9]+', ' ', txt)
#
    txt = re.sub(r'\b(\d{4})[ ]+(\d{4})\b', r'\1\2', txt)
    out = []
    for tok in txt.split():
#
        if len(tok) == 8 and tok[0] in '23456789':
            out.append(tok)
        elif len(tok) == 12 and tok.startswith('00852'):
            cand = tok[5:]
            if len(cand) == 8 and cand[0] in '23456789':
                out.append(cand)
#
    seen = set(); res = []
    for x in out:
        if x not in seen:
            seen.add(x); res.append(x)
    return res


def clean_name(s):
    if not s:
        return ''
    s = str(s).replace('\r',' ').replace('\n',' ').strip()
    s = re.sub(r'\s+', ' ', s)
    return s.strip(' ",')


records = []


def add(company_en, company_zh, phone, address, source, source_url, category, licence=''):
    phones = norm_phone(phone)
    en = clean_name(company_en)
    zh = clean_name(company_zh)
    if not en and not zh:
        return
    if not phones:
        return
#
    records.append({
        'company_en': en,
        'company_zh': zh,
        'phone': phones[0],
        'phone_all': '|'.join(phones),
        'address': clean_name(address),
        'source': source,
        'source_url': source_url,
        'category': category,
        'licence': clean_name(licence),
    })


#
try:
    d = json.load(open(os.path.join(S, 'electrical.json'), encoding='utf-8-sig'))
    hdr = d['Header']
    idx = {h: i for i, h in enumerate(hdr)}
    for r in d['Data']:
        add(r[idx['English Name']], r[idx['Chinese Name']], r[idx['Telephone']],
            (r[idx['Address']] or '').replace('<BR>', ' '),
            'the regionxxxxx-xxxxxxx',
            'https://www.emsd.gov.example/filemanager/en/content_458/dataset/registered_electrical_contractor.xlsx',
            'xxxx', r[idx['Registered Electrical Contractor No.']])
except Exception as e:
    print('electrical ERR', e)

#
try:
    d = json.load(open(os.path.join(S, 'food_importers.json'), encoding='utf-8-sig'))
    for x in d:
        add(x.get('enBusName'), x.get('cnBusName'), x.get('telNo'),
            (x.get('enBusAddr') or '') + ' ' + (x.get('cnBusAddr') or ''),
            'the regionxxxx-xxxxxxxxxxx',
            'https://www.ftp.cfs.gov.example/enquiry/registered_trader_data.json',
            'xxxx', x.get('trn', ''))
except Exception as e:
    print('food ERR', e)

#
try:
    d = json.load(open(os.path.join(S, 'lift.json'), encoding='utf-8-sig'))
    hdr = d['Header']
    for r in d['Data']:
        add(r[0], r[1], r[4], r[2], 'the regionxxxxx-xxxxxxxx',
            'https://www.emsd.gov.example/filemanager/en/content_808/dataset/registered_lift_contractor.xlsx',
            'xxxxx')
except Exception as e:
    print('lift ERR', e)

# CSV sources: try multiple encodings
def read_csv(path):
    for enc in ('utf-8-sig', 'big5', 'cp950', 'gb18030', 'latin-1'):
        try:
            with open(path, encoding=enc) as f:
                return list(csv.reader(f))
        except (UnicodeDecodeError, Exception):
            continue
    return []

#
try:
    rows = read_csv(os.path.join(S, 'security.csv'))
    hdr = rows[0]
    for r in rows[1:]:
        if len(r) < 6:
            continue
        add(r[0], '', r[5], r[4], 'the regionxxxxxxxxxxx-xxxxcompany',
            'https://www.sb.gov.example/datagovhk/sgsia/data_en.csv', 'xxxx', r[3])
except Exception as e:
    print('security ERR', e)

#
try:
    rows = read_csv(os.path.join(S, 'shipping.csv'))
    hdr = rows[0]
    idx = {h.strip(): i for i, h in enumerate(hdr)}
    ti = idx.get('Telephone Number', 4)
    ni = idx.get('Company Name', 0)
    ai = idx.get('Address', 2)
    ci = idx.get('Category', 8) if 'Category' in idx else None
    for r in rows[1:]:
        if len(r) <= ti:
            continue
        add(r[ni], '', r[ti], r[ai], 'the regionxxx-xxxx',
            'https://www.mardep.gov.example/en/pub_services/pdf/sd.csv',
            'xx/xx', r[ci] if ci is not None and len(r) > ci else '')
except Exception as e:
    print('shipping ERR', e)

#
try:
    rows = read_csv(os.path.join(S, 'veh_workshop.csv'))
    hdr = rows[0]
    idx = {h.strip(): i for i, h in enumerate(hdr)}
    ei = next((i for i,h in enumerate(hdr) if 'English' in h and 'Name' in h), 2)
    zi = next((i for i,h in enumerate(hdr) if 'Traditional' in h and 'Name' in h), 1)
    ti = next((i for i,h in enumerate(hdr) if 'Telephone' in h), 9)
    ai = next((i for i,h in enumerate(hdr) if 'English' in h and 'Address' in h), 8)
    for r in rows[1:]:
        if len(r) <= ti:
            continue
        add(r[ei], r[zi], r[ti], r[ai], 'the regionxxxxx-xxxxxxxx',
            'https://www.emsd.gov.example/filemanager/en/content_650/dataset/registered_vehicle_maintenance_workshops.csv',
            'xxxx')
except Exception as e:
    print('veh_workshop ERR', e)

#
try:
    rows = read_csv(os.path.join(S, 'gas_contractor.csv'))
    hdr = rows[0]
    idx = {h.strip(): i for i, h in enumerate(hdr)}
    ei = next((i for i,h in enumerate(hdr) if 'English Company' in h), 1)
    zi = next((i for i,h in enumerate(hdr) if 'Chinese Company' in h), 2)
    ti = next((i for i,h in enumerate(hdr) if 'Telephone' in h), 5)
    ai = next((i for i,h in enumerate(hdr) if 'Address (English)' in h), 14)
    for r in rows[1:]:
        if len(r) <= ti:
            continue
        add(r[ei], r[zi], r[ti], r[ai], 'the regionxxxxx-xxxxxxx',
            'https://www.emsd.gov.example/filemanager/en/content_227/dataset/overall_rgc.csv',
            'xxxx')
except Exception as e:
    print('gas_contractor ERR', e)

out = os.path.join(BASE, 'data', 'gov_records.json')
json.dump(records, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TOTAL records:', len(records))
from collections import Counter
c = Counter(r['source'] for r in records)
for k, v in c.items():
    print('  ', v, k)
