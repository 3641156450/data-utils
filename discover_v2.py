# -*- coding: utf-8 -*-
"""xxxxxxxxxassociation/xxsource -> xxxphonexxxx。
xx: python discover_v2.py [--proxy http://127.0.0.1:7890]
xx: data/discovered_sources.json (xxxx)
"""
import requests, re, os, json, time, warnings, argparse, sys
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote_plus, urlparse, urljoin

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'discovered_sources.json')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36',
     'Accept-Language': 'zh-RG,zh;q=0.9,en;q=0.8'}
PH = re.compile(r'(?<!\d)(?:[23569]\d{3}[\s\-]\d{4}|[23569]\d{7})(?!\d)')

#
KNOWN = re.compile(r'yelo|siteH|hktb|chamber\.org|cma\.org|siteG|yellow|yp\.com|mihuiii|google|'
                   r'hkwatch|hketa|pwsdal|hkkp|hkmma|jewelryshows|hkdea|jja\.com|hksfc|hkgbca|hkfootwear|'
                   r'fiata|hkaiaia|hkiaia|exhibitions\.org|regionmarble|hkcbmia|acra|esca\.rg|hkff|'
                   r'hkccma|hkama|hkoptical|hkgsgu|hk3dpa|hkgcsmb|hkeia|hkelectro|hkpbma|hksme\.rg|'
                   r'hkapmc|hkfc|hkcia|hkca\.com|foundry|hktahk|hkpswta|hkmpta|hkpma|hkpmsa|hkpca|'
                   r'hkfa\.rg|leatherassn|hkprinters|hkeama|garment\.org|pvchk|mingluji|siteH\.com|'
                   r'facebook|youtube|wikipedia|gov\.rg|\.gov\b', re.I)

QUERIES = [
    'the region xxxx xxxx phone site:rg',
    'the region xxxx xx company contact phone xx',
    'the region xx xxxxx phone exhibitor list phone',
    'Region guild members directory phone site:.rg',
    'the region xx companyxx xx phone ltdcompany',
    'the region xx xxxxx phone filetype:pdf',
    'the region xxx chamber xxxx phone',
    'the region contractor xx phone ltdcompany -gov',
    'the region xx xx chamber xx phone',
    'the region xx xx xx phone',
    'the region xx chamber xxxx phone',
    'the region xx xchamber xx phone',
    'the region xx xxx association phone',
    'Region trade association member list telephone -gov.example',
    'the region xx xxxx xx phone',
    'the region xx xx chamber xx phone',
    'the region xx xx chamber xx phone',
    'the region xx xx chamber xx phone',
    'the region xx xx mfg xx phone',
    'the region xx xx chamber xx phone',
]


def bing_search(session, q, proxy):
    u = f'https://www.bing.com/search?q={quote_plus(q)}&count=20&mkt=zh-RG'
    urls = []
    try:
        r = session.get(u, headers=H, timeout=25, proxies=proxy, verify=False)
        soup = BeautifulSoup(r.text, 'lxml')
        for a in soup.select('li.b_algo h2 a[href]'):
            urls.append(a['href'])
    except Exception:
        pass
    if not urls:
#
        try:
            r = session.get(f'https://www.bing.com/search?q={quote_plus(q)}&format=rss',
                            headers=H, timeout=25, proxies=proxy, verify=False)
            for m in re.findall(r'<link>(https?://[^<]+)</link>', r.text):
                if 'bing.com' not in m:
                    urls.append(m)
        except Exception:
            pass
    return urls


def probe(session, url, proxy):
    try:
        r = session.get(url, headers=H, timeout=20, proxies=proxy, verify=False)
        r.encoding = r.apparent_encoding or 'utf-8'
        t = r.text
        nph = len(set(x.replace(' ', '').replace('-', '') for x in PH.findall(t)))
#
        soup = BeautifulSoup(t, 'lxml')
        sub = []
        for a in soup.find_all('a', href=True):
            if re.search(r'xx|xx|member|xx|xx|directory', a.get_text(' ', strip=True) + a['href'], re.I):
                full = urljoin(url, a['href'])
                if urlparse(full).netloc == urlparse(url).netloc:
                    sub.append(full)
        return {'url': url, 'status': r.status_code, 'phones': nph, 'member_links': list(dict.fromkeys(sub))[:5]}
    except Exception as e:
        return {'url': url, 'status': 'ERR', 'phones': 0, 'member_links': [], 'err': str(e)[:60]}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--proxy', default='')  # xxxx; xxxx http://127.0.0.1:7890
    ap.add_argument('--workers', type=int, default=6)
    args = ap.parse_args()
    proxy = {'http': args.proxy, 'https': args.proxy} if args.proxy else None

    s = requests.Session()
#
    found = {}
    for q in QUERIES:
        urls = bing_search(s, q, proxy)
        new = []
        for u in urls:
            dom = urlparse(u).netloc
            if dom and not KNOWN.search(dom + u):
                if dom not in found:
                    found[dom] = {'example': u, 'query': q}
                    new.append(dom)
        print(f'[{len(new):2d}x] {q[:40]} -> {new[:4]}')
        time.sleep(0.4)
    print(f'\nxx {len(found)} xxxx')

#
    results = []
    def work(dom, info):
        r = probe(s, info['example'], proxy)
        r['domain'] = dom
        r['query'] = info['query']
        return r
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(work, d, i) for d, i in list(found.items())[:60]]
        for f in as_completed(futs):
            try:
                results.append(f.result())
            except Exception:
                pass
    results.sort(key=lambda x: -x.get('phones', 0))
    print('\n== xxxx(xphonexxx) ==')
    for r in results:
        if r.get('phones', 0) > 0 or r.get('status') == 200:
            print(f"ph={r.get('phones',0):>3} {r['status']!s:>4} {r['domain'][:40]:40s} links={len(r.get('member_links',[]))}")
    tmp = OUT + '.tmp'
    json.dump(results, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print('saved ->', OUT)
