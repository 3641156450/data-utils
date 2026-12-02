# -*- coding: utf-8 -*-
"""搜索引擎批量发现新协会/名录源 -> 探测带电话的会员页。
用法: python discover_v2.py [--proxy http://127.0.0.1:7890]
输出: data/discovered_sources.json (探测结果)
"""
import requests, re, os, json, time, warnings, argparse, sys
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote_plus, urlparse, urljoin

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'discovered_sources.json')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36',
     'Accept-Language': 'zh-HK,zh;q=0.9,en;q=0.8'}
PH = re.compile(r'(?<!\d)(?:[23569]\d{3}[\s\-]\d{4}|[23569]\d{7})(?!\d)')

# 已知/已用域名, 排除重复发现
KNOWN = re.compile(r'yelo|hktdc|hktb|chamber\.org|cma\.org|openrice|yellow|yp\.com|mihuiii|google|'
                   r'hkwatch|hketa|pwsdal|hkkp|hkmma|jewelryshows|hkdea|jja\.com|hksfc|hkgbca|hkfootwear|'
                   r'fiata|hkaiaia|hkiaia|exhibitions\.org|hongkongmarble|hkcbmia|acra|esca\.hk|hkff|'
                   r'hkccma|hkama|hkoptical|hkgsgu|hk3dpa|hkgcsmb|hkeia|hkelectro|hkpbma|hksme\.hk|'
                   r'hkapmc|hkfc|hkcia|hkca\.com|foundry|hktahk|hkpswta|hkmpta|hkpma|hkpmsa|hkpca|'
                   r'hkfa\.hk|leatherassn|hkprinters|hkeama|garment\.org|pvchk|mingluji|hktdc\.com|'
                   r'facebook|youtube|wikipedia|gov\.hk|\.gov\b', re.I)

QUERIES = [
    '香港 工業總會 會員名錄 電話 site:hk',
    '香港 同業工會 會員 公司 聯絡 電話 名單',
    '香港 展會 參展商名單 電話 exhibitor list 電話',
    'Hong Kong guild members directory phone site:.hk',
    '香港 學會 公司會員 名單 電話 有限公司',
    '香港 聯會 會員通訊錄 電話 filetype:pdf',
    '香港 進出口 商會 會員名單 電話',
    '香港 承建商 名冊 電話 有限公司 -gov',
    '香港 汽車 維修 商會 會員 電話',
    '香港 傢俬 廠商 名錄 電話',
    '香港 燈飾 商會 會員名錄 電話',
    '香港 手袋 廠商會 名錄 電話',
    '香港 眼鏡 批發商 協會 電話',
    'Hong Kong trade association member list telephone -gov.hk',
    '香港 五金 商業總會 會員 電話',
    '香港 米行 糧油 商會 會員 電話',
    '香港 燒味 餐飲 商會 名單 電話',
    '香港 紙業 印刷 商會 會員 電話',
    '香港 皮革 手袋 製造 名錄 電話',
    '香港 珠寶 批發 商會 名錄 電話',
]


def bing_search(session, q, proxy):
    u = f'https://www.bing.com/search?q={quote_plus(q)}&count=20&mkt=zh-HK'
    urls = []
    try:
        r = session.get(u, headers=H, timeout=25, proxies=proxy, verify=False)
        soup = BeautifulSoup(r.text, 'lxml')
        for a in soup.select('li.b_algo h2 a[href]'):
            urls.append(a['href'])
    except Exception:
        pass
    if not urls:
        # 退回 RSS 接口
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
        # 找会员名录子链接
        soup = BeautifulSoup(t, 'lxml')
        sub = []
        for a in soup.find_all('a', href=True):
            if re.search(r'會員|会员|member|名錄|名录|directory', a.get_text(' ', strip=True) + a['href'], re.I):
                full = urljoin(url, a['href'])
                if urlparse(full).netloc == urlparse(url).netloc:
                    sub.append(full)
        return {'url': url, 'status': r.status_code, 'phones': nph, 'member_links': list(dict.fromkeys(sub))[:5]}
    except Exception as e:
        return {'url': url, 'status': 'ERR', 'phones': 0, 'member_links': [], 'err': str(e)[:60]}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--proxy', default='')  # 直连可用; 需要时传 http://127.0.0.1:7890
    ap.add_argument('--workers', type=int, default=6)
    args = ap.parse_args()
    proxy = {'http': args.proxy, 'https': args.proxy} if args.proxy else None

    s = requests.Session()
    # 1) 搜索收割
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
        print(f'[{len(new):2d}新] {q[:40]} -> {new[:4]}')
        time.sleep(0.4)
    print(f'\n发现 {len(found)} 个新域名')

    # 2) 探测首页电话产出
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
    print('\n== 探测结果(按电话数排序) ==')
    for r in results:
        if r.get('phones', 0) > 0 or r.get('status') == 200:
            print(f"ph={r.get('phones',0):>3} {r['status']!s:>4} {r['domain'][:40]:40s} links={len(r.get('member_links',[]))}")
    tmp = OUT + '.tmp'
    json.dump(results, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print('saved ->', OUT)
