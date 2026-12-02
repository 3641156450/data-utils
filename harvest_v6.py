# -*- coding: utf-8 -*-
"""xxx: xxxxxxx hkoptical(237phone) + xx foundry xx + hkcia。
xx data/harvest_v6_records.json
"""
import requests, re, json, os, time, warnings
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'harvest_v6_records.json')


def get(u, timeout=30, retry=2, enc=None):
    for i in range(retry + 1):
        try:
            r = requests.get(u, headers=H, timeout=timeout, verify=False)
            if r.status_code == 200:
                r.encoding = enc or r.apparent_encoding or 'utf-8'
                return r.text
        except Exception:
            time.sleep(0.6 * (i + 1))
    return ''


def phones(txt):
    out = []
    for m in re.finditer(r'(?<!\d)([23569]\d{3})[\s\-](\d{4})(?!\d)', txt):
        out.append(m.group(1) + m.group(2))
    for m in re.finditer(r'(?<!\d)([23569]\d{7})(?!\d)', txt):
        out.append(m.group(1))
    seen = set(); res = []
    for p in out:
        if p not in seen:
            seen.add(p); res.append(p)
    return res


def mk(name, phone, src, url, cat):
    name = re.sub(r'\s+', ' ', (name or '').strip()).strip(' ",')
    if not name or not phone:
        return None
    return {'company_en': '', 'company_zh': '', 'name': name, 'phone': phone,
            'address': '', 'email': '', 'source': src, 'source_url': url, 'category': cat}


#
def hkoptical():
    src, cat = 'the regionxxxxmfgxchamber', 'xxmfg'
    u = 'https://www.hkoptical.org.example/member_list.html'
    t = get(u, enc='utf-8')
    out = []
#
    for m in re.finditer(r'm\.push\s*\((.*?m\d+\.html"\s*)\)', t, re.S):
        args = re.findall(r'"([^"]*)"', m.group(1))
        if len(args) < 7:
            continue
        en = args[1].strip()
        zh = args[2].strip()
        tel = args[5]
        ps = phones(tel)
        if not ps or not (en or zh):
            continue
        name = (en + ' ' + zh).strip()
        r = mk(name, ps[0], src, u, cat)
        if r:
            out.append(r)
    return out


#
def foundry():
    src, cat = 'the regionxxxxx', 'xxxx'
    out = []
    letters = 'abcdefghijklmnopqrstuvwxyz'
    def page(u):
        t = get(u)
        soup = BeautifulSoup(t, 'lxml')
#
        items = []
        for tag in soup.find_all(['li', 'div', 'p', 'td']):
            txt = tag.get_text(' ', strip=True)
            if 'xxxx' in txt or 'xxxx' in txt or 'Member ID' in txt:
#
                nm = re.split(r'xxxx|xxxx|Member ID', txt)[0].strip()
                nm = re.sub(r'\s+', ' ', nm)
                if 3 < len(nm) < 120 and re.search(r'[\u4e00-\u9fffA-Za-z]', nm):
                    items.append(nm)
        return items
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(page, f'https://www.foundry.org.example/en/member/{c}.html') for c in letters]
        futs += [ex.submit(page, f'https://www.foundry.org.example/member/{c}_52879.html') for c in letters]
        for f in as_completed(futs):
            for nm in f.result():
                r = mk(nm, '', src, 'https://www.foundry.org.example/', cat)
                if r:
                    out.append(r)
#
#
#
    detail_urls = set()
    def links(u):
        t = get(u)
        soup = BeautifulSoup(t, 'lxml')
        res = []
        for a in soup.find_all('a', href=True):
            h = a['href']
            if re.search(r'(member|detail).*\d+\.html|\.html\?id=|member/\w+/\d+', h):
                res.append(h)
        return res
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(links, f'https://www.foundry.org.example/en/member/{c}.html') for c in letters]
        for f in as_completed(futs):
            for h in f.result():
                detail_urls.add(h)
    def detail(h):
        from urllib.parse import urljoin
        full = urljoin('https://www.foundry.org.example/', h)
        t = get(full)
        ps = [p for p in phones(t) if p not in ('24635388', '24642298')]
        if not ps:
            return None
        soup = BeautifulSoup(t, 'lxml')
#
        nm = ''
        if soup.title:
            nm = soup.title.get_text(' ', strip=True)
        h1 = soup.find(['h1', 'h2'])
        if h1 and len(h1.get_text(strip=True)) > 3:
            nm = h1.get_text(' ', strip=True)
        nm = re.sub(r'(the regionxxxxx|Member|xx).*$', '', nm).strip(' -|')
        return mk(nm, ps[0], src, full, cat)
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(detail, h) for h in list(detail_urls)[:800]]
        for f in as_completed(futs):
            try:
                r = f.result()
                if r:
                    out.append(r)
            except Exception:
                pass
    return out


if __name__ == '__main__':
    allr = []
    for fn in [hkoptical, foundry]:
        try:
            rs = fn()
            print(f'{fn.__name__}: {len(rs)} x')
            allr.extend(rs)
        except Exception as e:
            print(f'{fn.__name__} ERR: {e}')
    tmp = OUT + '.tmp'
    json.dump(allr, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print('TOTAL', len(allr), '->', OUT)
