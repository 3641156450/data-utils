#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""解析 data.gov.hk 政府开放数据中的注册企业名录,统一为结构化记录。
输出: data/gov_records.json  每条 {company_en, company_zh, phone, address, source, source_url, category}
"""
import json, csv, re, os

BASE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(BASE, 'data', 'gov_samples')


def norm_phone(raw):
    """从任意文本提取香港电话号码,返回规范化的8位号码列表。"""
    if not raw:
        return []
    raw = str(raw).replace('\u00a0', ' ').replace('\uff10','0').replace('\uff11','1').replace('\uff12','2').replace('\uff13','3').replace('\uff14','4').replace('\uff15','5').replace('\uff16','6').replace('\uff17','7').replace('\uff18','8').replace('\uff19','9')
    txt = raw.replace('(852)', '').replace('+852', '').replace('852-', '').replace('852 ', '')
    txt = re.sub(r'[^0-9]+', ' ', txt)
    # 把 "2878 2800" / "2878-2800" 这类4+4空格分隔号码合并为8位连写
    txt = re.sub(r'\b(\d{4})[ ]+(\d{4})\b', r'\1\2', txt)
    out = []
    for tok in txt.split():
        # 8位固话/手机: 2/3/4/5/6/9 开头(香港固话2-3开头,手机5/6/9开头)
        if len(tok) == 8 and tok[0] in '23456789':
            out.append(tok)
        elif len(tok) == 12 and tok.startswith('00852'):
            cand = tok[5:]
            if len(cand) == 8 and cand[0] in '23456789':
                out.append(cand)
    # 去除连续重复(如 28619711,28619735 保留两个不同号码)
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
    # 用第一个号码作主号码,多余号码另起记录(同一公司不同号码亦可作不同联系点,但先只取主号)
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


# 1. 注册电业承包商 (JSON) - 14719
try:
    d = json.load(open(os.path.join(S, 'electrical.json'), encoding='utf-8-sig'))
    hdr = d['Header']
    idx = {h: i for i, h in enumerate(hdr)}
    for r in d['Data']:
        add(r[idx['English Name']], r[idx['Chinese Name']], r[idx['Telephone']],
            (r[idx['Address']] or '').replace('<BR>', ' '),
            '香港机电工程署-注册电业承包商',
            'https://www.emsd.gov.hk/filemanager/en/content_458/dataset/registered_electrical_contractor.xlsx',
            '电业工程', r[idx['Registered Electrical Contractor No.']])
except Exception as e:
    print('electrical ERR', e)

# 2. 食物进口商/分销商 (JSON) - 12210
try:
    d = json.load(open(os.path.join(S, 'food_importers.json'), encoding='utf-8-sig'))
    for x in d:
        add(x.get('enBusName'), x.get('cnBusName'), x.get('telNo'),
            (x.get('enBusAddr') or '') + ' ' + (x.get('cnBusAddr') or ''),
            '香港食安中心-注册食物进口商及分销商',
            'https://www.ftp.cfs.gov.hk/enquiry/registered_trader_data.json',
            '食品贸易', x.get('trn', ''))
except Exception as e:
    print('food ERR', e)

# 3. 注册升降机承包商 (JSON) - 44
try:
    d = json.load(open(os.path.join(S, 'lift.json'), encoding='utf-8-sig'))
    hdr = d['Header']
    for r in d['Data']:
        add(r[0], r[1], r[4], r[2], '香港机电工程署-注册升降机承包商',
            'https://www.emsd.gov.hk/filemanager/en/content_808/dataset/registered_lift_contractor.xlsx',
            '升降机工程')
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

# 4. 保安公司
try:
    rows = read_csv(os.path.join(S, 'security.csv'))
    hdr = rows[0]
    for r in rows[1:]:
        if len(r) < 6:
            continue
        add(r[0], '', r[5], r[4], '香港保安及护卫服务业管理局-持牌保安公司',
            'https://www.sb.gov.hk/datagovhk/sgsia/data_en.csv', '保安服务', r[3])
except Exception as e:
    print('security ERR', e)

# 5. 航运名录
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
        add(r[ni], '', r[ti], r[ai], '香港海事处-航运名录',
            'https://www.mardep.gov.hk/en/pub_services/pdf/sd.csv',
            '航运/物流', r[ci] if ci is not None and len(r) > ci else '')
except Exception as e:
    print('shipping ERR', e)

# 6. 汽车维修工场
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
        add(r[ei], r[zi], r[ti], r[ai], '香港机电工程署-注册汽车维修工场',
            'https://www.emsd.gov.hk/filemanager/en/content_650/dataset/registered_vehicle_maintenance_workshops.csv',
            '汽车维修')
except Exception as e:
    print('veh_workshop ERR', e)

# 7. 气体承包商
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
        add(r[ei], r[zi], r[ti], r[ai], '香港机电工程署-注册气体承包商',
            'https://www.emsd.gov.hk/filemanager/en/content_227/dataset/overall_rgc.csv',
            '气体工程')
except Exception as e:
    print('gas_contractor ERR', e)

out = os.path.join(BASE, 'data', 'gov_records.json')
json.dump(records, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TOTAL records:', len(records))
from collections import Counter
c = Counter(r['source'] for r in records)
for k, v in c.items():
    print('  ', v, k)
