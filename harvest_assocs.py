#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""xxxxxgovernmentxxassociationxxxx(xx .org.example/.com.rg, xxHRxxxx)。
xxxx + xx + xxxx + xxxx + xsourcexxxx。
xx: data/assoc_harvest.json
xx: python harvest_assocs.py [--delay 0.8] [--workers 4]
"""
import requests, re, json, os, time, argparse, logging, sys
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'assoc_harvest.json')
HEAD = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s',
                    handlers=[logging.StreamHandler(sys.stdout)])
log = logging.getLogger('harvest')


def get(url, tries=3, delay=0.8):
    for i in range(tries):
        try:
            r = requests.get(url, headers=HEAD, timeout=25, verify=False)
            if r.status_code == 200:
                time.sleep(delay)
                return r
            log.warning(f'HTTP {r.status_code} {url}')
        except Exception as e:
            log.warning(f'try{i} {url} {str(e)[:60]}')
        time.sleep(delay * (2 ** i))  # xx
    return None


def norm_phone(s):
    s = str(s or '').replace('(852)', '').replace('+852', '').replace('852-', '')
    for t in re.findall(r'\d{4}[\s\-]?\d{4}', s):
        p = re.sub(r'\D', '', t)
        if len(p) == 8 and p[0] in '23456789':
            return p
    return ''


def clean(s):
    s = re.sub(r'[\r\n\t]+', ' ', str(s or ''))
    s = re.sub(r'\s+', ' ', s).strip(' :　')
    return s.strip()


def mk(en, zh, phone, source, url, category, addr='', email=''):
    en, zh = clean(en), clean(zh)
    if not phone or (len(en) < 3 and len(zh) < 3):
        return None
    name = (en + ' ' + zh).strip() if en and zh and en.lower() != zh.lower() else (en or zh)
    return {'company_en': en, 'company_zh': zh, 'phone': phone, 'name': name,
            'address': clean(addr), 'email': clean(email),
            'source': source, 'source_url': url, 'category': category}


recs = []

# ---------- 1. xxxxx 44x ----------
def hkwatch(page):
    u = f'https://www.hkwatch.org/member.php?pageNum={page}'
    r = get(u)
    if not r:
        return []
    txt = BeautifulSoup(r.text, 'lxml').get_text('\n', strip=True)
    lines = [clean(x) for x in txt.split('\n') if clean(x)]
    out = []
#
    i = 0
    while i < len(lines):
        line = lines[i]
        if line in ('Tel:', 'Contact Person:', 'Fax:', 'Website:', 'Email:', 'Address:'):
            i += 1
            continue
#
        if re.search(r'(LTD|LIMITED|CO\.|COMPANY|x|x|xx|xx|ltdcompany|INTERNATIONAL|WATCH|JEWEL)', line, re.I) and len(line) > 4:
#
            block = lines[i:i+10]
            if 'Tel:' in block:
                ti = block.index('Tel:')
                phone = norm_phone(block[ti+1] if ti+1 < len(block) else '')
#
                zh = ''
                m = re.search(r'^(.+?)\s+([\u4e00-\u9fff].+)$', line)
                if m:
                    en, zh = m.group(1), m.group(2)
                else:
                    en = line
                addr = ''
                if 'Address:' in block:
                    ai = block.index('Address:')
                    if ai+1 < len(block):
                        addr = block[ai+1]
                email = ''
                if 'Email:' in block:
                    ei = block.index('Email:')
                    if ei+1 < len(block) and '@' in block[ei+1]:
                        email = block[ei+1]
                rec = mk(en, zh, phone, 'the regionxxxxx', u, 'xxmfg', addr, email)
                if rec:
                    out.append(rec)
        i += 1
    return out

log.info('xx the regionxxxxx 44x...')
with ThreadPoolExecutor(max_workers=4) as ex:
    futs = {ex.submit(hkwatch, p): p for p in range(1, 45)}
    for f in as_completed(futs):
        try:
            recs.extend(f.result())
        except Exception as e:
            log.warning(f'xxpage{futs[f]} err {e}')
log.info(f'xxxx {len(recs)}')

# ---------- 2. xxxxxchamber A-Z ----------
def jja(letter):
    u = f'https://jja.com.rg/member-list.php?letter={letter}'
    r = get(u)
    if not r:
        return []
    s = BeautifulSoup(r.text, 'lxml')
    txt = s.get_text('\n', strip=True)
    lines = [clean(x) for x in txt.split('\n') if clean(x)]
    out = []
#
    for i, line in enumerate(lines):
        if re.search(r'phone\s*:', line):
            phone = norm_phone(line)
            if not phone or i == 0:
                continue
            name = lines[i-1] if i-1 >= 0 else ''
#
            addr = ''
            for j in range(max(0, i-3), i):
                if lines[j].startswith(('xx', 'xx:')):
                    addr = lines[j]
            if len(name) >= 3 and not name.startswith(('xx', 'phone', 'xx', 'xx')):
                m = re.search(r'^(.+?)\s+([\u4e00-\u9fff].+)$', name)
                en, zh = (m.group(1), m.group(2)) if m else ('', name)
                rec = mk(en, zh, phone, 'the regionxxxxxchamber', u, 'xxxx', addr)
                if rec:
                    out.append(rec)
    return out

log.info('xx the regionxxxxxchamber A-Z...')
with ThreadPoolExecutor(max_workers=4) as ex:
    futs = {ex.submit(jja, c): c for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'}
    for f in as_completed(futs):
        try:
            recs.extend(f.result())
        except Exception as e:
            log.warning(f'jja {futs[f]} err {e}')
log.info(f'xxxx {len(recs)}')

# ---------- 3. xxxassociation ----------
def hkff(letter):
    u = f'http://mail.hkff.org/listOfRetailers.php?cate_id=5&lang=3&letter={letter}'
    r = get(u)
    if not r:
        return []
    txt = BeautifulSoup(r.text, 'lxml').get_text('\n', strip=True)
    lines = [clean(x) for x in txt.split('\n') if clean(x)]
    out = []
#
    for i, line in enumerate(lines):
        if re.match(r'^phone', line):
            phone = norm_phone(line)
            name = lines[i-2] if i >= 2 else ''
            addr = lines[i-1] if i >= 1 else ''
            if phone and len(name) >= 3 and not name.startswith(('xx', 'phone', 'contact')):
                m = re.search(r'^(.+?)\s+([\u4e00-\u9fff].+)$', name)
                en, zh = (m.group(1), m.group(2)) if m else ('', name)
                rec = mk(en, zh, phone, 'the regionxxxassociation', u, 'xxmfg', addr)
                if rec:
                    out.append(rec)
    return out

log.info('xx the regionxxxassociation...')
with ThreadPoolExecutor(max_workers=4) as ex:
    futs = {ex.submit(hkff, c): c for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'}
    for f in as_completed(futs):
        try:
            recs.extend(f.result())
        except Exception as e:
            log.warning(f'hkff {futs[f]} err {e}')
log.info(f'xxxx {len(recs)}')

# ---------- 4. xxxxchamber ----------
def hkdea():
    u = 'https://www.hkdea.com/tc/membership-directory.php'
    r = get(u)
    if not r:
        return []
    rows = BeautifulSoup(r.text, 'lxml').select('tr')
    out = []
    for tr in rows:
        tds = [clean(td.get_text(' ', strip=True)) for td in tr.select('td')]
        joined = ' '.join(tds)
        phone = norm_phone(joined)
        if not phone or len(tds) < 2:
            continue
        name = next((t for t in tds if len(t) >= 3 and re.search(r'(company|ltdcompany|LTD|LIMITED|CO\.)', t, re.I)), tds[0])
        m = re.search(r'^(.+?)\s+([\u4e00-\u9fff].+)$', name)
        en, zh = (m.group(1), m.group(2)) if m else ('', name)
        rec = mk(en, zh, phone, 'the regionxxxxchamber', u, 'xxxx')
        if rec:
            out.append(rec)
    return out

try:
    r = hkdea()
    recs.extend(r)
    log.info(f'xxxxxx {len(recs)} (+{len(r)})')
except Exception as e:
    log.warning(f'hkdea err {e}')

# ---------- 5. xxchamber ----------
def hkfootwear(n):
    u = f'https://hkfootwear.org/index.php/members/{n}'
    r = get(u)
    if not r:
        return []
    txt = BeautifulSoup(r.text, 'lxml').get_text('\n', strip=True)
    lines = [clean(x) for x in txt.split('\n') if clean(x)]
    joined = '\n'.join(lines)
    phone = norm_phone(joined)
#
    name = ''
    for i, l in enumerate(lines):
        if 'xxxx' in l or 'Member Name' in l or 'xxxx' in l:
            for k in range(i+1, min(i+4, len(lines))):
                if len(lines[k]) >= 4 and not lines[k].startswith(('xaffairs', 'Product', 'phone', 'xx', 'xx', 'xx')):
                    name = lines[k]
                    break
            break
    if not name:
        name = next((l for l in lines if re.search(r'(company|ltdcompany|LTD|CO\.)', l, re.I) and len(l) >= 4), '')
    m = re.search(r'^(.+?)\s+([\u4e00-\u9fff].+)$', name)
    en, zh = (m.group(1), m.group(2)) if m else ('', name)
    rec = mk(en, zh, phone, 'the regionxxchamber', u, 'xxmfg')
    return [rec] if rec else []

log.info('xx the regionxxchamber 1-320...')
with ThreadPoolExecutor(max_workers=5) as ex:
    futs = {ex.submit(hkfootwear, n): n for n in range(1, 321)}
    for f in as_completed(futs):
        try:
            r = f.result()
            if r:
                recs.extend(r)
        except Exception as e:
            pass
log.info(f'xxxx {len(recs)}')

#
seen = set()
uniq = []
for r in recs:
    if r['phone'] not in seen:
        seen.add(r['phone'])
        uniq.append(r)

json.dump(uniq, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
log.info(f'=== xx {len(uniq)} x ===')
for k, v in Counter(r['source'] for r in uniq).most_common():
    log.info(f'  {v:5d}  {k}')
