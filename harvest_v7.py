# -*- coding: utf-8 -*-
"""第七批新协会源: 三维打印/港九塑胶/电子业商会/电镀/塑料袋业/食品商会。
全部非政府行业公会免费会员名录。输出 data/harvest_v7_records.json
"""
import requests, re, json, os, time, warnings, html as htmlmod
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'harvest_v7_records.json')


def get(u, timeout=35, retry=2):
    for i in range(retry + 1):
        try:
            r = requests.get(u, headers=H, timeout=timeout, verify=False)
            if r.status_code == 200:
                r.encoding = r.apparent_encoding or 'utf-8'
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


def is_company(nm):
    nm = nm.strip()
    if not (4 < len(nm) < 100):
        return False
    if not re.search(r'[\u4e00-\u9fffA-Za-z]', nm):
        return False
    # 要含公司特征词
    return bool(re.search(r'公司|有限公司|廠|factory|ltd|limited|co\.|company|inc|企業|實業|商行|行$|學會|工作室', nm, re.I))


def mk(name, phone, src, url, cat, email=''):
    name = re.sub(r'\s+', ' ', htmlmod.unescape(name or '')).strip(' ",:')
    if not name or not phone or not is_company(name):
        return None
    return {'company_en': '', 'company_zh': '', 'name': name, 'phone': phone,
            'address': '', 'email': email, 'source': src, 'source_url': url, 'category': cat}


# ============ 通用: Google Sheets <table> 里 tr->td [公司, 邮箱, 电话, 网址] ============
def parse_table(url, src, cat):
    t = get(url)
    if not t:
        return []
    soup = BeautifulSoup(t, 'lxml')
    out = []
    for tr in soup.find_all('tr'):
        tds = tr.find_all('td')
        if len(tds) < 2:
            continue
        cells = [td.get_text(' ', strip=True) for td in tds]
        # 找公司名 cell(第一个像公司名的)
        nm = ''
        for c in cells:
            if is_company(c) and not phones(c):
                nm = c
                break
        # 找电话 cell
        ph = ''
        for c in cells:
            ps = phones(c)
            if ps:
                ph = ps[0]
                break
        email = ''
        for c in cells:
            em = re.search(r'[\w.\-]+@[\w.\-]+\.\w+', c)
            if em:
                email = em.group(0)
                break
        r = mk(nm, ph, src, url, cat, email)
        if r:
            out.append(r)
    return out


# ============ 通用: 渲染文本里 "公司名 ... 电话" 同块 ============
def parse_blocks(url, src, cat):
    t = get(url)
    if not t:
        return []
    soup = BeautifulSoup(t, 'lxml')
    for x in soup(['script', 'style']):
        x.decompose()
    out = []
    # 逐个 li/div/tr/p 块, 块内同时有公司名和电话
    for tag in soup.find_all(['tr', 'li', 'div', 'p']):
        txt = tag.get_text(' ', strip=True)
        ps = phones(txt)
        if not ps:
            continue
        # 提取块内所有像公司名的子串
        cands = []
        # 中文公司
        for m in re.finditer(r'[\u4e00-\u9fff][\u4e00-\u9fff0-9()（）·&\s]{2,40}?(?:有限公司|股份有限公司|有限公司|廠|实业公司|公司)', txt):
            cands.append(m.group(0).strip())
        # 英文公司
        for m in re.finditer(r'[A-Z][A-Za-z0-9&.,\'\-\s]{3,60}?(?:Ltd\.?|Limited|Co\.|Company|Inc\.|Industries|Enterprises)', txt):
            cands.append(m.group(0).strip())
        if not cands:
            continue
        nm = max(cands, key=len)
        r = mk(nm, ps[0], src, url, cat)
        if r:
            out.append(r)
    return out


SOURCES = [
    ('三维打印协会', 'https://hk3dpa.org/%e6%9c%83%e5%93%a1%e5%90%8d%e9%8c%84/', '3D打印', 'table'),
    ('港九塑胶制造商联合会', 'https://www.hkgcsmb.org.hk/blank-5', '塑胶制造', 'blocks'),
    ('香港电子业商会', 'https://www.hkeia.org/香港電子業名錄', '电子制造', 'blocks'),
    ('香港电镀业商会', 'https://www.hkelectro-plating.com/%e6%9c%83%e5%93%a1%e8%b3%87%e6%96%99/', '电镀', 'blocks'),
    ('香港塑料袋业厂商会', 'https://www.hkpbma.org.hk/member_info.php', '塑胶制造', 'blocks'),
    ('香港食品商会', 'https://www.hkfc.org.hk/zh_HK/members-services/', '食品', 'blocks'),
]

if __name__ == '__main__':
    allr = []
    def work(name, url, cat, kind):
        fn = parse_table if kind == 'table' else parse_blocks
        try:
            return name, fn(url, name, cat)
        except Exception as e:
            return name, []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(work, *s) for s in SOURCES]
        for f in as_completed(futs):
            name, rs = f.result()
            print(f'{name}: {len(rs)} 条')
            allr.extend(rs)
    tmp = OUT + '.tmp'
    json.dump(allr, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print('TOTAL', len(allr), '->', OUT)
