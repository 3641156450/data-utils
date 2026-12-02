# -*- coding: utf-8 -*-
"""抓取第二批非政府行业协会源(纯协会,零政府源)。
输出统一字段: company_en/company_zh/name/phone/address/email/source/source_url/category
带并发、重试、timeout; 结果写临时文件后原子替换。
"""
import requests, re, json, sys, os, time, warnings, argparse
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'harvest_v4_records.json')


def get(u, timeout=25, retry=2):
    for i in range(retry + 1):
        try:
            r = requests.get(u, headers=H, timeout=timeout, verify=False)
            if r.status_code == 200:
                r.encoding = r.apparent_encoding or 'utf-8'
                return r.text
        except Exception:
            time.sleep(0.8 * (i + 1))
    return ''


def norm_phones(txt):
    """提取香港固话8位或手机,排除传真年份。只取2/3/5/6/9开头。"""
    out = []
    for m in re.finditer(r'(?:\+?\(?852\)?[\s\-]?)?([23569]\d{3})[\s\-](\d{4})', txt):
        out.append(m.group(1) + m.group(2))
    for m in re.finditer(r'\b([23569]\d{7})\b', txt):
        out.append(m.group(1))
    seen = set(); res = []
    for p in out:
        if p not in seen:
            seen.add(p); res.append(p)
    return res


def first_phone(txt):
    p = norm_phones(txt)
    return p[0] if p else ''


def split_name(s):
    s = re.sub(r'^\*+', '', (s or '').strip())
    zh = re.findall(r'[\u4e00-\u9fff][\u4e00-\u9fff0-9()（）·&\s]{1,40}', s)
    en = re.sub(r'[\u4e00-\u9fff()（）·*]', ' ', s)
    en = re.sub(r'\s+', ' ', en).strip()
    zh = max(zh, key=len).strip() if zh else ''
    return en, zh


def mk(name, phone, addr, src, url, cat):
    en, zh = split_name(name)
    return {'company_en': en, 'company_zh': zh, 'name': (name or '').strip(),
            'phone': phone, 'address': addr or '', 'email': '', 'source': src,
            'source_url': url, 'category': cat}


# ============ 建筑承建商联会: 遍历所有会员号分页 ============
HKGBCA_PAGES = [
    '1306124463597175351',  # 155-198 (已含)
    '1308126837770018372', '1298514725750004375', '1517471713775291542',
    '1460953660069175141', '1271096571250000289', '1308127096481018496',
    '1593829573194046262', '1308127312635018591', '1474516987496108012',
    '1309573331736074808', '1784787437922018945', '1308127510584018679',
    '1308816699538012462', '1712976673472029117', '1517471738080291546',
]


def hkgbca_page(pid):
    u = f'https://www.hkgbca.com/showroom/model/F0034/templateCustomWebPage.do?customWebPageId={pid}&editCurrentLanguage=1271096570875000277&webId=1271096570828000276'
    txt = get(u)
    if not txt:
        return []
    s = BeautifulSoup(txt, 'lxml')
    # 主数据表是含 "號碼 公司名稱" 的那个td
    cell = None
    for td in s.select('td'):
        t = td.get_text(' ', strip=True)
        if '公司名稱' in t and '聯絡電話' in t and len(t) > 500:
            cell = t
            break
    if not cell:
        return []
    # 模式: 号码 公司名(中英,可能带*) 电话 传真 代表人
    # 号码是2-3位数字, 后跟空格和中文或*; 电话是 [23569]xxx xxxx
    out = []
    # 从表头后开始
    cell = cell.split('代表人', 1)[-1]
    # 用号码定位: (?:\d{2,3})\s+ 公司名 .*? 电话
    pat = re.compile(r'\b\d{2,3}\s+((?:\*?[\u4e00-\u9fff][^0-9]{1,50}?|(?:\*?[A-Z][A-Za-z&\.\s]{2,50}?)))\s+([23569]\d{3})\s+(\d{4})')
    for m in pat.finditer(cell):
        name = re.sub(r'\s+', ' ', m.group(1)).strip(' *')
        phone = m.group(2) + m.group(3)
        if len(name) < 4:
            continue
        out.append(mk(name, phone, '', '香港建筑业承建商联会', u, '建筑工程'))
    return out


# ============ 模具协会: 遍历 member_detail.php?id= ============
def hkmdc_one(i):
    u = f'https://hkmdc.org.hk/tc/member_detail.php?id={i}'
    txt = get(u)
    if not txt:
        return []
    s = BeautifulSoup(txt, 'lxml')
    full = s.get_text(' ', strip=True)
    # 公司名: 找 "公司名稱" 之后到 "會員編號" 之前
    m = re.search(r'公司名稱\s+(.*?)\s+會員編號', full)
    if not m:
        return []
    name = m.group(1).strip()
    phones = norm_phones(full)
    if not phones:
        return []
    # 排除协会自己电话27323188和年份
    phones = [p for p in phones if p not in ('2732', '3188') and p != '27323188']
    if not phones:
        return []
    return [mk(name, phones[0], '', '香港模具协会', u, '模具制造')]


# ============ 铸造业总会: a_XXXXX.html 详情 ============
def foundry_one(aid):
    u = f'https://www.foundry.org.hk/en/member/{aid}.html'
    txt = get(u)
    if not txt:
        return []
    s = BeautifulSoup(txt, 'lxml')
    full = s.get_text(' ', strip=True)
    # 公司名在页面前部, 通常用 h1/h2 或 "Membership code" 之前
    name = ''
    for tag in s.select('h1, h2, h3'):
        t = tag.get_text(' ', strip=True)
        if t and 'member' not in t.lower() and len(t) > 3:
            name = t; break
    if not name:
        m = re.search(r'Member Directory\s+(.*?)\s+Membership code', full)
        if m:
            name = m.group(1).strip()
    if not name or len(name) < 3:
        return []
    phones = [p for p in norm_phones(full) if p not in ('2463', '5388') and p != '24635388']
    if not phones:
        return []
    return [mk(name, phones[0], '', '香港铸造业总会', u, '金属铸造')]


# ============ 鞋业商会: /members/ID 详情 ============
def footwear_one(mid):
    u = f'https://hkfootwear.org/en/members/{mid}'
    txt = get(u)
    if not txt:
        return []
    s = BeautifulSoup(txt, 'lxml')
    full = s.get_text(' ', strip=True)
    m = re.search(r'Member Name:\s*(.*?)\s*Product:', full, re.I)
    if not m:
        m = re.search(r'會員名稱:\s*(.*?)\s*業務出品:', full)
    if not m:
        return []
    name = m.group(1).strip()
    phones = norm_phones(full)
    if not phones:
        return []
    return [mk(name, phones[0], '', '香港鞋业商会', u, '鞋业制造')]


# ============ 香港建造商会 hkca: 会员列表(公司名+可能详情) ============
def hkca():
    u = 'https://hkca.com.hk/members-list'
    txt = get(u)
    if not txt:
        return []
    s = BeautifulSoup(txt, 'lxml')
    out = []
    # 详情页链接
    for a in s.select('a[href]'):
        h = a.get('href', '')
        nm = a.get_text(' ', strip=True)
        if re.search(r'/(member|company|members)/[a-z0-9-]+', h, re.I) and len(nm) > 4:
            out.append(mk(nm, '', '', '香港建造商会', u, '建筑工程'))
    return out


# ============ 香港衣车协会 hkama: WP字母分类页 ============
def hkama_letter(l):
    u = f'https://www.hkama.org.hk/cn/category/member_all/member-{l}/'
    txt = get(u)
    if not txt:
        return []
    s = BeautifulSoup(txt, 'lxml')
    full = s.get_text('\n', strip=True)
    lines = [x.strip() for x in full.split('\n') if x.strip()]
    out = []
    # 会员条目通常: 公司中文名 / 英文名 / 地址 / 电话(852...)
    for i, ln in enumerate(lines):
        phones = norm_phones(ln)
        if phones and i > 0:
            # 往前找公司名
            name = ''
            for j in range(i - 1, max(-1, i - 4), -1):
                if re.search(r'[\u4e00-\u9fffA-Za-z]{4,}', lines[j]) and not norm_phones(lines[j]) \
                   and not any(k in lines[j] for k in ['地址', '電話', '分类', '地址', '会员']):
                    name = lines[j]; break
            if name and len(name) >= 4:
                out.append(mk(name, phones[0], '', '香港衣车协会', u, '缝制机械'))
    return out


# ============ 印刷业商会 hkprinters / 印艺学会 gaahk ============
def hkprinters():
    u = 'https://www.hkprinters.org/member_search.asp'
    txt = get(u)
    if not txt:
        return []
    s = BeautifulSoup(txt, 'lxml')
    full = s.get_text(' ', strip=True)
    out = []
    phones = norm_phones(full)
    # 若无电话则只保留公司名线索是无效的, 跳过
    return out


def run(selectors, workers=6):
    allrec = []
    jobs = []
    # 建筑联会所有分页
    if 'hkgbca' in selectors:
        for pid in HKGBCA_PAGES:
            jobs.append(('hkgbca', hkgbca_page, (pid,)))
    if 'hkmdc' in selectors:
        for i in range(900, 1050):
            jobs.append(('hkmdc', hkmdc_one, (i,)))
    if 'foundry' in selectors:
        # 从列表页取所有 a_XXXXX
        lst = get('https://www.foundry.org.hk/en/member/company-members.html')
        aids = list(dict.fromkeys(re.findall(r'(a_\d+)\.html', lst)))
        print(f'foundry 详情链接 {len(aids)}', file=sys.stderr)
        for a in aids:
            jobs.append(('foundry', foundry_one, (a,)))
    if 'footwear' in selectors:
        for mid in range(1, 260):
            jobs.append(('footwear', footwear_one, (mid,)))
    if 'hkca' in selectors:
        jobs.append(('hkca', hkca, ()))
    if 'hkama' in selectors:
        for l in 'abcdefghijklmnopqrstuvwxyz':
            jobs.append(('hkama', hkama_letter, (l,)))

    print(f'总任务 {len(jobs)}', file=sys.stderr)
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(fn, *args): (name, args) for name, fn, args in jobs}
        for fut in as_completed(futs):
            name, args = futs[fut]
            try:
                recs = fut.result()
            except Exception as e:
                recs = []
            done += 1
            if recs:
                allrec.extend(recs)
            if done % 50 == 0:
                print(f'  进度 {done}/{len(jobs)} 累计 {len(allrec)}', file=sys.stderr)

    # 去重(按电话+公司名)
    seen = set(); uniq = []
    for x in allrec:
        p = re.sub(r'\D', '', x['phone'])
        k = (p, re.sub(r'\s', '', x['name']).lower())
        if p and k not in seen:
            seen.add(k); uniq.append(x)
    from collections import Counter
    print('=== 各源产能 ===', file=sys.stderr)
    for k, v in Counter(x['source'] for x in uniq).most_common():
        print(f'  {v:5d}  {k}', file=sys.stderr)
    print(f'合计去重 {len(uniq)}', file=sys.stderr)

    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(uniq, f, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print(f'写入 {OUT}', file=sys.stderr)
    return uniq


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources', default='hkgbca,hkmdc,foundry,footwear,hkca,hkama')
    ap.add_argument('--workers', type=int, default=6)
    args = ap.parse_args()
    run([s.strip() for s in args.sources.split(',')], args.workers)
