# -*- coding: utf-8 -*-
"""xxJMAthe regionxxxxxxxxxx(xxxxjewelryshows.org,xgovernmentxSiteH)。
xx data/jewelry_ids.json xxxID, xxxxxxxxcompanyx+phone。
"""
import requests, re, json, os, sys, time, warnings
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
BASE = os.path.dirname(os.path.abspath(__file__))
IDS = os.path.join(BASE, 'data', 'jewelry_ids.json')
OUT = os.path.join(BASE, 'data', 'jewelry_records.json')


def get(u, timeout=20, retry=2):
    for i in range(retry + 1):
        try:
            r = requests.get(u, headers=H, timeout=timeout, verify=False)
            if r.status_code == 200:
                r.encoding = r.apparent_encoding or 'utf-8'
                return r.text
        except Exception:
            time.sleep(0.6 * (i + 1))
    return ''


def one(eid):
    u = f'https://www.jewelryshows.org/tc/visitor/exhibitor_directory_detail.php?id={eid}'
    txt = get(u)
    if not txt:
        return []
    s = BeautifulSoup(txt, 'lxml')
    full = s.get_text(' ', strip=True)
    m_en = re.search(r'companyxx\(x\)\s*(.*?)\s*companyxx\(x\)', full)
    m_zh = re.search(r'companyxx\(x\)\s*(.*?)\s*xxnumber', full)
    if not m_en and not m_zh:
        return []
    en = m_en.group(1).strip() if m_en else ''
    zh = m_zh.group(1).strip() if m_zh else ''
    name = (en + ' ' + zh).strip()
    # phone: "phone 27238020"
    m_tel = re.search(r'phone\s*\(?(\d{4})[\s\-]?(\d{4})', full)
    if not m_tel:
        m_tel = re.search(r'phone\s*(\d{8})', full)
        phone = m_tel.group(1) if m_tel else ''
    else:
        phone = m_tel.group(1) + m_tel.group(2)
    if not phone or len(phone) != 8 or phone[0] not in '23569':
        return []
#
    if 'the region' not in full[:full.find('xxxx') if 'xxxx' in full else 600]:
#
        pass
    return [{'company_en': en, 'company_zh': zh, 'name': name, 'phone': phone,
             'address': '', 'email': '', 'source': 'JMAthe regionxxxxxxxx',
             'source_url': u, 'category': 'xxxx'}]


if __name__ == '__main__':
    ids = json.load(open(IDS, encoding='utf-8'))
    print(f'xxID {len(ids)}', file=sys.stderr)
    out = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(one, i): i for i in ids}
        done = 0
        for f in as_completed(futs):
            done += 1
            try:
                out += f.result()
            except Exception:
                pass
            if done % 100 == 0:
                print(f'  xx {done}/{len(ids)} xx {len(out)}', file=sys.stderr)
#
    seen = set(); uniq = []
    for x in out:
        if x['phone'] not in seen:
            seen.add(x['phone']); uniq.append(x)
    print(f'xx {len(out)} xx {len(uniq)}', file=sys.stderr)
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(uniq, f, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print(f'xx {OUT}', file=sys.stderr)
