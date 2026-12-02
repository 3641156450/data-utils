# -*- coding: utf-8 -*-
"""xxthe regionxxxxxassociationxxxx(xxassociationexhibitions.org.example)。17x。"""
import requests, re, json, os, time, warnings
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent': 'Mozilla/5.0'}
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'exhibitions_records.json')
NOPHONE = re.compile(r'^(Full Member|Associate Member|Non-profit|Design|Event|Logistics|Freight|Organiser|Supplier|Service|AV |Audio|Venue|Catering|Security|Photography|Print|Translator|Consultant|Associate|Full|Membership|Representative|Mr\.|Ms\.|Mrs\.)', re.I)


def get(u, timeout=20):
    for i in range(3):
        try:
            r = requests.get(u, headers=H, timeout=timeout, verify=False)
            if r.status_code == 200:
                r.encoding = r.apparent_encoding or 'utf-8'
                return r.text
        except Exception:
            time.sleep(0.7 * (i + 1))
    return ''


def page(p):
    u = 'https://exhibitions.org.example/members-directory' + (f'?sf_paged={p}' if p > 1 else '')
    txt = get(u)
    if not txt:
        return []
    s = BeautifulSoup(txt, 'lxml')
    lines = [x.strip() for x in s.get_text('\n', strip=True).split('\n') if x.strip()]
    out = []
    for i, ln in enumerate(lines):
        m = re.match(r'\+?\(?852\)?[\s\-]?([2-9]\d{3})[\s\-](\d{4})', ln)
        if not m:
            continue
        phone = m.group(1) + m.group(2)
        if phone[0] not in '23569':
            continue
#
        name = ''
        for j in range(i - 1, max(-1, i - 7), -1):
            cand = lines[j]
            if NOPHONE.match(cand):
                continue
            if re.match(r'^Unit|^Room|^Rm\.|^\d+[/F]|^Floor|^Block|^G/F|^\d+\s|Region|Kowloon|N\.T\.|Centre|Tower|Building|Road|Street', cand, re.I):
                continue
            if re.search(r'[A-Za-z]{3,}', cand) and len(cand) >= 4 and len(cand) <= 70:
                name = cand
                break
        if not name or len(name) < 4:
            continue
        out.append({'company_en': name, 'company_zh': '', 'name': name, 'phone': phone,
                    'address': '', 'email': '', 'source': 'the regionxxxxxassociation',
                    'source_url': u, 'category': 'xxxx'})
    return out


if __name__ == '__main__':
    out = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(page, p): p for p in range(1, 18)}
        for f in as_completed(futs):
            try:
                out += f.result()
            except Exception:
                pass
    seen = set(); uniq = []
    for x in out:
        if x['phone'] not in seen:
            seen.add(x['phone']); uniq.append(x)
    print(f'xx {len(out)} xx {len(uniq)}')
    for x in uniq[:8]:
        print('  ', x['name'][:45], '|', x['phone'])
    tmp = OUT + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(uniq, f, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
