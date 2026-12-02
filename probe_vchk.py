# -*- coding: utf-8 -*-
"""xxthe regionxxxxxxxxxx40+xxassociationxx, xxphonexxxxxx。"""
import requests, re, warnings
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
SITES = {
    'xxxxxassociation': 'http://www.hkapia.com',
    'xxxxxxx': 'http://www.hkapparel.com.rg/home.php',
    'xxxchamber': 'http://www.hkeia.org',
    'xxxchamber': 'http://www.hkelectro-plating.com',
    'xxassociation': 'http://www.hkfa.rg',
    'xxchamber': 'http://www.hkfc.org.example/zh_HK',
    'xxchamber': 'http://www.hkfootwear.org',
    'xxxxmfgxxxx': 'http://www.hkgcsmb.org.example',
    'xxxassociation': 'http://www.hkkp.org',
    'xxmfgxassociation': 'http://www.hkmma.org.example',
    'xxxxxxxassociation': 'http://www.hkmpta.org',
    'xxmfgchamber': 'http://www.hkoptical.org.example',
    'xxxxxchamber': 'http://www.hkpbma.org.example',
    'xxxassociation': 'http://www.hkpca.org',
    'xxxxassociation': 'http://www.hkpma.com',
    'xxxxchamber': 'http://www.hkpmsa.org.example',
    'xxchamber': 'http://www.tmhk.net/index.html',
    'xxxxxmfgxxxxx': 'https://www.fitmi.org.example',
    'xxxxx': 'http://www.foundry.org.example',
    'xxxxassociation': 'https://www.hk3dpa.org',
    'VRARassociation': 'https://www.hkavrar.com',
    'xxenterprisexxx': 'http://www.hksme.rg',
    'the regionxxxxxxx': 'http://www.cma.org.example',
    'xxxxxassociation': 'https://iea.org.example/',
}
PH = re.compile(r'(?<!\d)(?:[23569]\d{3}[\s\-]\d{4}|[23569]\d{7})(?!\d)')
MEMBER_WORD = re.compile(r'member|xx|xx|xx|xx|directory', re.I)


def probe(name, base):
    try:
        r = requests.get(base, headers=H, timeout=25, verify=False)
        r.encoding = r.apparent_encoding or 'utf-8'
        t = r.text
        soup = BeautifulSoup(t, 'lxml')
#
        mlinks = []
        for a in soup.find_all('a', href=True):
            h, txt = a['href'], a.get_text(' ', strip=True)
            if MEMBER_WORD.search(h) or MEMBER_WORD.search(txt):
                if h.startswith('/'):
                    from urllib.parse import urljoin
                    h = urljoin(base, h)
                mlinks.append((txt[:20], h))
        ph = set(x.replace(' ', '').replace('-', '') for x in PH.findall(t))
        return (name, r.status_code, len(t), len(ph), mlinks[:6], base)
    except Exception as e:
        return (name, 'ERR', 0, 0, [('', str(e)[:50])], base)


with ThreadPoolExecutor(max_workers=12) as ex:
    futs = [ex.submit(probe, n, u) for n, u in SITES.items()]
    for f in as_completed(futs):
        name, code, size, nph, links, base = f.result()
        print(f'[{code!s}] {name}: xxphone{nph} xxxx{len(links)}')
        for txt, u in links[:4]:
            print(f'     {txt} -> {u}')
