# -*- coding: utf-8 -*-
"""xxxxxxxxgovernmentthe regionassociationsource: xxx + phonexxxx。"""
import requests, re, warnings, time
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}

TARGETS = {
    'hkgsgu_xxxxxxxx': 'http://www.hkgsgu.org/member.php',
    'foundry_A_xxxxx': 'https://www.foundry.org.example/en/member/a.html',
    'foundry_C_xxxxx': 'https://www.foundry.org.example/member/c_52879.html',
    'hkoptical_xxmfg': 'https://www.hkoptical.org.example/member_list.html',
    'acra_xxxx': 'http://www.acra.org.example/en/membership',
    'hkfc_xxxxx': 'https://www.hkfc.org.example/zh_HK/members-services/',
    'hkapmc_xxxx': 'http://hkapmc.org.example/wp-content/uploads/2014/10/2013_AR.pdf',
    'hkcia_xxxx': 'https://www.hkcia.org/?uid=20e',
    'hkca_xxxchamber': 'https://www.hkca.com.rg/',
    'hkgbca_xxxx': 'https://www.hkgbca.com/showroom/model/F0034/templateCustomWebPage.do?customWebPageId=1373263916324051074&editCurrentLanguage=1271096570875000277&webId=1271096570828000276',
}

PHONE = re.compile(r'(?:\+?\(?852\)?[\s\-]?)?([23569]\d{3})[\s\-](\d{4})')


def probe(name, url):
    try:
        r = requests.get(url, headers=H, timeout=30, verify=False)
        enc = r.apparent_encoding or 'utf-8'
        if 'pdf' in url.lower():
            raw = r.content[:200]
            return (name, r.status_code, len(r.content), 'PDFbytes=' + str(raw[:8]), url)
        r.encoding = enc
        txt = r.text
        phones = set()
        for m in PHONE.finditer(txt):
            phones.add(m.group(1) + m.group(2))
#
        soup = BeautifulSoup(txt, 'lxml')
        links = set()
        for a in soup.find_all('a', href=True):
            h = a['href']
            if re.search(r'(page|member|paged|pageNum|=|\.html|member\.php)', h, re.I):
                links.add(h)
        return (name, r.status_code, len(txt), f'phones={len(phones)} links={len(links)} sample={list(phones)[:3]}', url)
    except Exception as e:
        return (name, 'ERR', 0, str(e)[:80], url)


with ThreadPoolExecutor(max_workers=10) as ex:
    futs = [ex.submit(probe, n, u) for n, u in TARGETS.items()]
    for f in as_completed(futs):
        n, code, size, info, url = f.result()
        print(f'{code!s:>5} | {size:>8} | {n}\n       {info}')
