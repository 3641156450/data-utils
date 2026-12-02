# -*- coding: utf-8 -*-
"""探测新一批免费非政府香港协会源: 可达性 + 电话条数预估。"""
import requests, re, warnings, time
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36'}

TARGETS = {
    'hkgsgu_金银首饰工商总会': 'http://www.hkgsgu.org/member.php',
    'foundry_A_铸造业总会': 'https://www.foundry.org.hk/en/member/a.html',
    'foundry_C_铸造业总会': 'https://www.foundry.org.hk/member/c_52879.html',
    'hkoptical_眼镜制造': 'https://www.hkoptical.org.hk/member_list.html',
    'acra_空调制冷': 'http://www.acra.org.hk/en/membership',
    'hkfc_食品委员会': 'https://www.hkfc.org.hk/zh_HK/members-services/',
    'hkapmc_物业管理': 'http://hkapmc.org.hk/wp-content/uploads/2014/10/2013_AR.pdf',
    'hkcia_创意产业': 'https://www.hkcia.org/?uid=20e',
    'hkca_建造业商会': 'https://www.hkca.com.hk/',
    'hkgbca_建筑联会': 'https://www.hkgbca.com/showroom/model/F0034/templateCustomWebPage.do?customWebPageId=1373263916324051074&editCurrentLanguage=1271096570875000277&webId=1271096570828000276',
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
        # 找分页线索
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
