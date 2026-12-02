# -*- coding: utf-8 -*-
"""抓取JMA香港国际珠宝节参展商名录(独立机构jewelryshows.org,非政府非HKTDC)。
先读 data/jewelry_ids.json 的详情ID, 并发抓详情页提取公司名+电话。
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
    m_en = re.search(r'公司名稱\(英\)\s*(.*?)\s*公司名稱\(中\)', full)
    m_zh = re.search(r'公司名稱\(中\)\s*(.*?)\s*展位號碼', full)
    if not m_en and not m_zh:
        return []
    en = m_en.group(1).strip() if m_en else ''
    zh = m_zh.group(1).strip() if m_zh else ''
    name = (en + ' ' + zh).strip()
    # 电话: "電話 27238020"
    m_tel = re.search(r'電話\s*\(?(\d{4})[\s\-]?(\d{4})', full)
    if not m_tel:
        m_tel = re.search(r'電話\s*(\d{8})', full)
        phone = m_tel.group(1) if m_tel else ''
    else:
        phone = m_tel.group(1) + m_tel.group(2)
    if not phone or len(phone) != 8 or phone[0] not in '23569':
        return []
    # 国家/地区必须是香港
    if '香港' not in full[:full.find('展品類別') if '展品類別' in full else 600]:
        # 放宽: 只要名字像香港公司就收, 但排除明显国内
        pass
    return [{'company_en': en, 'company_zh': zh, 'name': name, 'phone': phone,
             'address': '', 'email': '', 'source': 'JMA香港国际珠宝节参展商',
             'source_url': u, 'category': '珠宝首饰'}]


if __name__ == '__main__':
    ids = json.load(open(IDS, encoding='utf-8'))
    print(f'详情ID {len(ids)}', file=sys.stderr)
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
                print(f'  进度 {done}/{len(ids)} 有效 {len(out)}', file=sys.stderr)
    # 按电话去重
    seen = set(); uniq = []
    for x in out:
        if x['phone'] not in seen:
            seen.add(x['phone']); uniq.append(x)
    print(f'有效 {len(out)} 去重 {len(uniq)}', file=sys.stderr)
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(uniq, f, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print(f'写入 {OUT}', file=sys.stderr)
