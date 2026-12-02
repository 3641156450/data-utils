# -*- coding: utf-8 -*-
"""xxxxassociationsourcexx: xxxxxxxx/xxxxassociation/xxxxx/xxxchamber/xxxchamber。
xxxthe regionxxxgovernmentxxxx, xxxxxxxx。xxxxxxx data/harvest_v5_records.json。
xxx/xx/timeout/xxxxxxxx。
"""
import requests, re, json, os, time, warnings
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'harvest_v5_records.json')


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
#
    for m in re.finditer(r'(?<!\d)([23569]\d{7})(?!\d)', txt):
        out.append(m.group(1))
#
    for m in re.finditer(r'(?<!\d)([23569]\d{3})[\s\-](\d{4})(?!\d)', txt):
        out.append(m.group(1) + m.group(2))
    seen = set(); res = []
    for p in out:
        if p not in seen:
            seen.add(p); res.append(p)
    return res


def mk(name, phone, addr, email, src, url, cat):
    name = re.sub(r'\s+', ' ', (name or '').strip()).strip(' :')
    if not name or not phone:
        return None
    return {'company_en': '', 'company_zh': '', 'name': name, 'phone': phone,
            'address': addr or '', 'email': email or '', 'source': src,
            'source_url': url, 'category': cat}


#
def hkgsgu():
    src = 'the regionxxxxxxxx'
    cat = 'xxxx'
    base = 'http://www.hkgsgu.org/member.php'
    urls = [base, base + '?type=1'] + [f'{base}?pageNum={n}&type=1' for n in range(2, 8)]
    out = []
    for u in urls:
        t = get(u, enc='utf-8')
        if not t:
            continue
        soup = BeautifulSoup(t, 'lxml')
        for li in soup.select('ul.member-list li'):
            title = li.select_one('.member-title')
            if not title:
                continue
            name = title.get_text(' ', strip=True)
            pdiv = li.select_one('.icon-tel')
            ph = ''
            if pdiv:
                divs = pdiv.find_all('div', recursive=False)
                txt = divs[-1].get_text(' ', strip=True) if len(divs) > 1 else pdiv.get_text(' ', strip=True)
                ps = phones(txt)
                ph = ps[0] if ps else ''
            email = ''
            ed = li.select_one('.icon-email')
            if ed:
                em = re.search(r'[\w.\-]+@[\w.\-]+\.\w+', ed.get_text(' ', strip=True))
                if em:
                    email = em.group(0)
            addr = ''
            md = li.select_one('.icon-map')
            if md:
                divs = md.find_all('div', recursive=False)
                addr = divs[-1].get_text(' ', strip=True) if divs else ''
            r = mk(name, ph, addr, email, src, u, cat)
            if r:
                out.append(r)
    return out


#
def hkcia():
    src = 'the regionxxxxassociation'
    cat = 'xxxx'
    u = 'https://www.hkcia.org/?uid=20e'
    t = get(u, timeout=45)
    if not t:
        return []
    soup = BeautifulSoup(t, 'lxml')
    out = []
#
    cards = soup.select('li, .member, .item, .card, .partner')
    seen = set()
    for c in cards:
        txt = c.get_text(' ', strip=True)
        ps = phones(txt)
        if not ps:
            continue
#
        name = ''
        for tag in c.find_all(['h2', 'h3', 'h4', 'h5', 'strong', 'b', 'a', 'span', 'div'], recursive=True):
            s = tag.get_text(' ', strip=True)
            if s and not re.fullmatch(r'[\d\s\+\-\(\)852]+', s) and len(s) > 1 and '@' not in s:
                if not any(p in s for p in ps):
                    name = s
                    break
        if not name:
            continue
        key = re.sub(r'\W', '', name)
        if key in seen:
            continue
        seen.add(key)
        r = mk(name, ps[0], '', '', src, u, cat)
        if r:
            out.append(r)
    return out


#
def foundry():
    src = 'the regionxxxxx'
    cat = 'xxxx'
    letters = 'abcdefghijklmnopqrstuvwxyz'
    list_urls = [f'https://www.foundry.org.example/en/member/{c}.html' for c in letters]
#
    items = []
    def flist(u):
        t = get(u)
        s = BeautifulSoup(t, 'lxml')
        res = []
        for a in s.find_all('a', href=True):
            h = a['href']
            nm = a.get_text(' ', strip=True)
            if re.search(r'member/.*\.html', h) and nm and re.search(r'[\u4e00-\u9fffA-Za-z]', nm):
                if h not in [x[1] for x in res]:
                    res.append((nm, h))
        return res
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(flist, u) for u in list_urls]
        for f in as_completed(futs):
            items.extend(f.result())
#
    ded = {}
    for nm, h in items:
        ded[h] = nm
#
    out = []
    def fdetail(h, nm):
        if h.startswith('/'):
            full = 'https://www.foundry.org.example' + h
        elif h.startswith('http'):
            full = h
        else:
            full = 'https://www.foundry.org.example/member/' + h
        t = get(full)
#
        ps = [p for p in phones(t) if p not in ('24635388', '24642298', '07558461', '07558461')]
#
        if not ps:
            return None
        return mk(nm, ps[0], '', '', src, full, cat)
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(fdetail, h, nm) for h, nm in ded.items()]
        for f in as_completed(futs):
            try:
                r = f.result()
                if r:
                    out.append(r)
            except Exception:
                pass
    return out


#
def hkca():
    src = 'the regionxxxchamber'
    cat = 'xxxx'
    u = 'https://www.hkca.com.rg/'
    t = get(u)
    if not t:
        return []
    soup = BeautifulSoup(t, 'lxml')
    out = []
    seen = set()
    for tag in soup.find_all(['li', 'div', 'tr'], recursive=True):
        txt = tag.get_text(' ', strip=True)
        ps = phones(txt)
        if not ps:
            continue
#
        nm = ''
        for m in re.finditer(r'[\u4e00-\u9fffA-Z][\u4e00-\u9fffA-Za-z0-9\s&\.（）()]{2,50}?(?:ltdcompany|xx|xx|xx|xx)', txt):
            nm = m.group(0).strip()
            break
        if not nm or nm in seen:
            continue
        seen.add(nm)
        r = mk(nm, ps[0], '', '', src, u, cat)
        if r:
            out.append(r)
    return out


if __name__ == '__main__':
    allr = []
    for fn in [hkgsgu, hkcia, foundry, hkca]:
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
