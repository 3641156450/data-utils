# -*- coding: utf-8 -*-
"""第九批: 补全之前分页没抓完的高产站 - hkwatch钟表(pageNum到40) / hkdea工程装饰(type) / hkcbmia。
输出 data/harvest_v9_records.json
"""
import requests, re, json, os, time, warnings, html as htmlmod
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'harvest_v9_records.json')


def get(u, timeout=25, retry=2):
    for i in range(retry + 1):
        try:
            r = requests.get(u, headers=H, timeout=timeout, verify=False)
            if r.status_code == 200:
                r.encoding = r.apparent_encoding or 'utf-8'
                return r.text
        except Exception:
            time.sleep(0.5 * (i + 1))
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
    name = re.sub(r'\s+', ' ', htmlmod.unescape(name or '')).strip(' ",:')
    if not name or not phone or len(name) < 3:
        return None
    return {'company_en': '', 'company_zh': '', 'name': name, 'phone': phone,
            'address': '', 'email': '', 'source': src, 'source_url': url, 'category': cat}


# ============ hkwatch 钟表业总会: 公司名块 + Tel ============
def hkwatch():
    src, cat = '香港钟表业总会', '钟表制造'
    out = []
    def page(n):
        u = f'https://www.hkwatch.org/member.php?pageNum={n}'
        t = get(u)
        soup = BeautifulSoup(t, 'lxml')
        res = []
        # 结构: 公司名(大写行) ... Contact Person: ... Tel: xxxx
        text = soup.get_text('\n', strip=True)
        # 按公司块切: 公司名通常是含 LTD/有限公司/實業 的行
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        cur_name = ''
        for i, l in enumerate(lines):
            if re.search(r'\b(LTD|LIMITED|CO\.|COMPANY|MANUFACT|INDUST|實業|有限公司|鐘錶|錶廠|公司)\b', l, re.I) and not re.search(r'Tel|Fax|Email|Address|Contact', l, re.I):
                cur_name = l
            if re.search(r'^Tel[:：\s]', l, re.I) or re.match(r'^\(?852\)?[\s\-]*\d', l):
                ps = phones(l)
                if ps and cur_name:
                    res.append((cur_name, ps[0]))
        return u, res
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(page, n) for n in range(1, 41)]
        for f in as_completed(futs):
            u, res = f.result()
            for nm, ph in res:
                r = mk(nm, ph, src, u, cat)
                if r:
                    out.append(r)
    return out


# ============ hkdea 工程装饰 type 枚举 ============
def hkdea():
    src, cat = '香港工程装饰商会', '装修工程'
    out = []
    def page(n):
        u = f'https://www.hkdea.com/tc/membership-directory.php?type={n}'
        t = get(u)
        soup = BeautifulSoup(t, 'lxml')
        res = []
        for tr in soup.find_all('tr'):
            cells = [td.get_text(' ', strip=True) for td in tr.find_all(['td', 'th'])]
            txt = ' '.join(cells)
            ps = phones(txt)
            if not ps:
                continue
            nm = ''
            for c in cells:
                if re.search(r'有限公司|公司|engineer|ltd|limited|工程|企業', c, re.I) and not phones(c):
                    nm = c
                    break
            if nm:
                res.append((nm, ps[0]))
        return u, res
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(page, n) for n in range(1, 9)]
        for f in as_completed(futs):
            u, res = f.result()
            for nm, ph in res:
                r = mk(nm, ph, src, u, cat)
                if r:
                    out.append(r)
    return out


if __name__ == '__main__':
    allr = []
    for fn in [hkwatch, hkdea]:
        try:
            rs = fn()
            print(f'{fn.__name__}: {len(rs)} 条')
            allr.extend(rs)
        except Exception as e:
            print(f'{fn.__name__} ERR: {e}')
    tmp = OUT + '.tmp'
    json.dump(allr, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print('TOTAL', len(allr), '->', OUT)
