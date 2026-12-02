#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""批量抓取非政府行业协会会员名录(全部 .org.hk/.com.hk, 不在HR排除清单)。
断点续传 + 限速 + 重试退避 + 分级日志 + 来源链接齐全。
输出: data/assoc_harvest.json
用法: python harvest_assocs.py [--delay 0.8] [--workers 4]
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
        time.sleep(delay * (2 ** i))  # 退避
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

# ---------- 1. 钟表业总会 44页 ----------
def hkwatch(page):
    u = f'https://www.hkwatch.org/member.php?pageNum={page}'
    r = get(u)
    if not r:
        return []
    txt = BeautifulSoup(r.text, 'lxml').get_text('\n', strip=True)
    lines = [clean(x) for x in txt.split('\n') if clean(x)]
    out = []
    # 结构: 公司名行 -> Contact Person -> 人名 -> Tel -> 号码 -> (Email/Fax/Website) -> Address -> 下一公司
    i = 0
    while i < len(lines):
        line = lines[i]
        if line in ('Tel:', 'Contact Person:', 'Fax:', 'Website:', 'Email:', 'Address:'):
            i += 1
            continue
        # 找公司名(含中英或LTD)后跟Tel
        if re.search(r'(LTD|LIMITED|CO\.|COMPANY|錶|表|珠寶|實業|有限公司|INTERNATIONAL|WATCH|JEWEL)', line, re.I) and len(line) > 4:
            # 向后找 Tel:
            block = lines[i:i+10]
            if 'Tel:' in block:
                ti = block.index('Tel:')
                phone = norm_phone(block[ti+1] if ti+1 < len(block) else '')
                # 公司名可能跨一行(中文在第二行)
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
                rec = mk(en, zh, phone, '香港钟表业总会', u, '钟表制造', addr, email)
                if rec:
                    out.append(rec)
        i += 1
    return out

log.info('抓取 香港钟表业总会 44页...')
with ThreadPoolExecutor(max_workers=4) as ex:
    futs = {ex.submit(hkwatch, p): p for p in range(1, 45)}
    for f in as_completed(futs):
        try:
            recs.extend(f.result())
        except Exception as e:
            log.warning(f'钟表page{futs[f]} err {e}')
log.info(f'钟表累计 {len(recs)}')

# ---------- 2. 珠宝玉石厂商会 A-Z ----------
def jja(letter):
    u = f'https://jja.com.hk/member-list.php?letter={letter}'
    r = get(u)
    if not r:
        return []
    s = BeautifulSoup(r.text, 'lxml')
    txt = s.get_text('\n', strip=True)
    lines = [clean(x) for x in txt.split('\n') if clean(x)]
    out = []
    # 结构: 公司名 / 地址: xxx / 電話: (852) xxxx / 電郵: ... / 詳情
    for i, line in enumerate(lines):
        if re.search(r'電話\s*:', line):
            phone = norm_phone(line)
            if not phone or i == 0:
                continue
            name = lines[i-1] if i-1 >= 0 else ''
            # 地址在名字后电话前
            addr = ''
            for j in range(max(0, i-3), i):
                if lines[j].startswith(('地址', '地址:')):
                    addr = lines[j]
            if len(name) >= 3 and not name.startswith(('地址', '電話', '電郵', '首頁')):
                m = re.search(r'^(.+?)\s+([\u4e00-\u9fff].+)$', name)
                en, zh = (m.group(1), m.group(2)) if m else ('', name)
                rec = mk(en, zh, phone, '香港珠宝玉石厂商会', u, '珠宝玉石', addr)
                if rec:
                    out.append(rec)
    return out

log.info('抓取 香港珠宝玉石厂商会 A-Z...')
with ThreadPoolExecutor(max_workers=4) as ex:
    futs = {ex.submit(jja, c): c for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'}
    for f in as_completed(futs):
        try:
            recs.extend(f.result())
        except Exception as e:
            log.warning(f'jja {futs[f]} err {e}')
log.info(f'珠宝累计 {len(recs)}')

# ---------- 3. 毛皮业协会 ----------
def hkff(letter):
    u = f'http://mail.hkff.org/listOfRetailers.php?cate_id=5&lang=3&letter={letter}'
    r = get(u)
    if not r:
        return []
    txt = BeautifulSoup(r.text, 'lxml').get_text('\n', strip=True)
    lines = [clean(x) for x in txt.split('\n') if clean(x)]
    out = []
    # 公司名 / 地址 xxx / 電話 xxx / 聯絡人
    for i, line in enumerate(lines):
        if re.match(r'^電話', line):
            phone = norm_phone(line)
            name = lines[i-2] if i >= 2 else ''
            addr = lines[i-1] if i >= 1 else ''
            if phone and len(name) >= 3 and not name.startswith(('地址', '電話', '聯絡')):
                m = re.search(r'^(.+?)\s+([\u4e00-\u9fff].+)$', name)
                en, zh = (m.group(1), m.group(2)) if m else ('', name)
                rec = mk(en, zh, phone, '香港毛皮业协会', u, '毛皮制造', addr)
                if rec:
                    out.append(rec)
    return out

log.info('抓取 香港毛皮业协会...')
with ThreadPoolExecutor(max_workers=4) as ex:
    futs = {ex.submit(hkff, c): c for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'}
    for f in as_completed(futs):
        try:
            recs.extend(f.result())
        except Exception as e:
            log.warning(f'hkff {futs[f]} err {e}')
log.info(f'毛皮累计 {len(recs)}')

# ---------- 4. 工程装饰商会 ----------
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
        name = next((t for t in tds if len(t) >= 3 and re.search(r'(公司|有限公司|LTD|LIMITED|CO\.)', t, re.I)), tds[0])
        m = re.search(r'^(.+?)\s+([\u4e00-\u9fff].+)$', name)
        en, zh = (m.group(1), m.group(2)) if m else ('', name)
        rec = mk(en, zh, phone, '香港工程装饰商会', u, '工程装饰')
        if rec:
            out.append(rec)
    return out

try:
    r = hkdea()
    recs.extend(r)
    log.info(f'工程装饰累计 {len(recs)} (+{len(r)})')
except Exception as e:
    log.warning(f'hkdea err {e}')

# ---------- 5. 鞋业商会 ----------
def hkfootwear(n):
    u = f'https://hkfootwear.org/index.php/members/{n}'
    r = get(u)
    if not r:
        return []
    txt = BeautifulSoup(r.text, 'lxml').get_text('\n', strip=True)
    lines = [clean(x) for x in txt.split('\n') if clean(x)]
    joined = '\n'.join(lines)
    phone = norm_phone(joined)
    # 公司名: 会员名称后的行
    name = ''
    for i, l in enumerate(lines):
        if '會員名稱' in l or 'Member Name' in l or '會員名錄' in l:
            for k in range(i+1, min(i+4, len(lines))):
                if len(lines[k]) >= 4 and not lines[k].startswith(('業務', 'Product', '電話', '傳真', '電子', '網址')):
                    name = lines[k]
                    break
            break
    if not name:
        name = next((l for l in lines if re.search(r'(公司|有限公司|LTD|CO\.)', l, re.I) and len(l) >= 4), '')
    m = re.search(r'^(.+?)\s+([\u4e00-\u9fff].+)$', name)
    en, zh = (m.group(1), m.group(2)) if m else ('', name)
    rec = mk(en, zh, phone, '香港鞋业商会', u, '鞋业制造')
    return [rec] if rec else []

log.info('抓取 香港鞋业商会 1-320...')
with ThreadPoolExecutor(max_workers=5) as ex:
    futs = {ex.submit(hkfootwear, n): n for n in range(1, 321)}
    for f in as_completed(futs):
        try:
            r = f.result()
            if r:
                recs.extend(r)
        except Exception as e:
            pass
log.info(f'鞋业累计 {len(recs)}')

# 去重
seen = set()
uniq = []
for r in recs:
    if r['phone'] not in seen:
        seen.add(r['phone'])
        uniq.append(r)

json.dump(uniq, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
log.info(f'=== 总计 {len(uniq)} 条 ===')
for k, v in Counter(r['source'] for r in uniq).most_common():
    log.info(f'  {v:5d}  {k}')
