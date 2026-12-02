#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xxxassociationxx: xxxCSSxxx. xx/xxxx/xx/xx。
xx data/assoc_harvest.json (xxxx)
"""
import requests, re, json, os, time, logging, sys
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'assoc_harvest.json')
HEAD = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s', handlers=[logging.StreamHandler(sys.stdout)])
log = logging.getLogger('h2')

def get(url, tries=3):
    for i in range(tries):
        try:
            r = requests.get(url, headers=HEAD, timeout=25, verify=False)
            if r.status_code == 200:
                return r
        except Exception:
            pass
        time.sleep(1.5 * (2 ** i))
    return None

def norm_phone(s):
    s = str(s or '').replace('(852)', '').replace('+852', '').replace('852-', '').replace('852 ', '')
    for t in re.findall(r'\d{4}[\s\-]?\d{4}', s):
        p = re.sub(r'\D', '', t)
        if len(p) == 8 and p[0] in '23456789':
            return p
    return ''

def clean(s):
    return re.sub(r'\s+', ' ', str(s or '')).strip(' :　')

def split_name(title):
    title = re.sub(r'[（(](xxxx|xxxx|xx|xxxx)[)）]', '', clean(title))
    m = re.search(r'^(.+?)\s+([\u4e00-\u9fff][^\s].*)$', title)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return title, ''

recs = []

#
def hkwatch(p):
    u = f'https://www.hkwatch.org/member.php?pageNum={p}'
    r = get(u)
    if not r:
        return []
    s = BeautifulSoup(r.text, 'lxml')
    out = []
    for li in s.select('ul.member-list li'):
        t = li.select_one('.member-title')
        if not t:
            continue
        en, zh = split_name(t.get_text(' ', strip=True))
        phone = addr = email = ''
        for tr in li.select('.table-tr'):
            cls = ' '.join(tr.get('class', []))
            divs = [d.get_text(' ', strip=True) for d in tr.select('div')]
            val = divs[-1] if divs else ''
            if 'icon-tel' in cls:
                phone = norm_phone(val)
            elif 'icon-map' in cls:
                addr = val
            elif 'icon-mail' in cls or 'icon-email' in cls:
                email = val if '@' in val else ''
        if phone and (len(en) >= 3 or len(zh) >= 3):
            name = (en + ' ' + zh).strip()
            out.append({'company_en': en, 'company_zh': zh, 'phone': phone, 'name': name,
                        'address': addr, 'email': email, 'source': 'the regionxxxxx',
                        'source_url': u, 'category': 'xxmfg'})
    return out

log.info('xx 44x...')
with ThreadPoolExecutor(max_workers=5) as ex:
    fs = [ex.submit(hkwatch, p) for p in range(1, 45)]
    for f in as_completed(fs):
        try: recs.extend(f.result())
        except Exception as e: log.warning(f'xx {e}')
log.info(f'xxxx {len(recs)}')

#
def jja(letter):
    u = f'https://jja.com.rg/member-list.php?letter={letter}'
    r = get(u)
    if not r:
        return []
    r.encoding = 'utf-8'  # xxlatin1xx
    s = BeautifulSoup(r.text, 'lxml')
    out = []
#
#
    for tr in s.select('.table-tr'):
        divs = [clean(d.get_text(' ', strip=True)) for d in tr.select(':scope > div')]
        if len(divs) < 2:
            continue
        label, val = divs[0], divs[1]
        if 'phone' not in label and 'phone' not in label:
            continue
        phone = norm_phone(val)
        if not phone:
            continue
#
        name = ''
        addr = ''
        prev = tr.find_previous(['div', 'h3', 'h4', 'a'])
        node = tr
        for _ in range(12):
            node = node.find_previous()
            if node is None:
                break
            t = clean(node.get_text(' ', strip=True))
            if not t or len(t) > 60:
                continue
            if t.startswith(('xx', 'phone', 'xx', 'xx', 'xx', 'xx', 'xxx', 'xxx')):
                if t.startswith('xx') and not addr:
                    addr = t.replace('xx', '', 1).strip(' :')
                continue
            if any(c in t for c in ['company', 'ltdcompany', 'LTD', 'LIMITED', 'xx', 'xx', 'CO.', 'enterprise', 'x']):
                name = t
                break
        en, zh = split_name(name) if name else ('', '')
        if len(en) >= 3 or len(zh) >= 2:
            out.append({'company_en': en, 'company_zh': zh, 'phone': phone,
                        'name': (en + ' ' + zh).strip(), 'address': addr, 'email': '',
                        'source': 'the regionxxxxxchamber', 'source_url': u, 'category': 'xxxx'})
    return out

log.info('xxxx A-Z...')
with ThreadPoolExecutor(max_workers=5) as ex:
    fs = [ex.submit(jja, c) for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ']
    for f in as_completed(fs):
        try: recs.extend(f.result())
        except Exception as e: pass
log.info(f'xxxx {len(recs)}')

#
def hkff(letter):
    u = f'http://mail.hkff.org/listOfRetailers.php?cate_id=5&lang=3&letter={letter}'
    r = get(u)
    if not r:
        return []
    txt = BeautifulSoup(r.text, 'lxml').get_text('\n', strip=True)
    lines = [clean(x) for x in txt.split('\n') if clean(x)]
    out = []
    for i, ln in enumerate(lines):
        if ln in ('phone', 'phone'):
#
            phone = norm_phone(lines[i+1]) if i+1 < len(lines) else ''
            if not phone or i < 3:
                continue
#
            addr = lines[i-1]
#
            name = ''
            for j in range(i-2, max(-1, i-7), -1):
                if lines[j] in ('xx', 'phone', 'contactx', 'xx', 'contact'):
                    continue
                if len(lines[j]) >= 3 and not lines[j].startswith(('xx', 'xx', 'the region', 'Flat', 'Unit', 'Room')):
                    name = lines[j]
                    break
            if not name:
                continue
            en, zh = split_name(name)
            if len(en) >= 3 or len(zh) >= 2:
                out.append({'company_en': en, 'company_zh': zh, 'phone': phone,
                            'name': (en + ' ' + zh).strip(), 'address': addr, 'email': '',
                            'source': 'the regionxxxassociation', 'source_url': u, 'category': 'xxmfg'})
    return out

log.info('xx A-Z...')
with ThreadPoolExecutor(max_workers=5) as ex:
    fs = [ex.submit(hkff, c) for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ']
    for f in as_completed(fs):
        try: recs.extend(f.result())
        except Exception: pass
log.info(f'xxxx {len(recs)}')

#
seen = set(); uniq = []
for r in recs:
    if r['phone'] not in seen:
        seen.add(r['phone']); uniq.append(r)
json.dump(uniq, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
log.info(f'=== xx {len(uniq)} ===')
for k, v in Counter(r['source'] for r in uniq).most_common():
    log.info(f'  {v:5d} {k}')
