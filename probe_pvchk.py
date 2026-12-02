# -*- coding: utf-8 -*-
"""探测香港工业专业评审局列出的40+实业协会官网, 找带电话的会员名录页。"""
import requests, re, warnings
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
SITES = {
    '汽车零部件协会': 'http://www.hkapia.com',
    '制衣同业协进会': 'http://www.hkapparel.com.hk/home.php',
    '电子业商会': 'http://www.hkeia.org',
    '电镀业商会': 'http://www.hkelectro-plating.com',
    '家私协会': 'http://www.hkfa.hk',
    '食品商会': 'http://www.hkfc.org.hk/zh_HK',
    '鞋业商会': 'http://www.hkfootwear.org',
    '港九塑胶制造商联合会': 'http://www.hkgcsmb.org.hk',
    '塑胶业协会': 'http://www.hkkp.org',
    '金属制造业协会': 'http://www.hkmma.org.hk',
    '模具及产品科技协会': 'http://www.hkmpta.org',
    '眼镜制造商会': 'http://www.hkoptical.org.hk',
    '塑料袋业厂商会': 'http://www.hkpbma.org.hk',
    '线路板协会': 'http://www.hkpca.org',
    '塑胶机械协会': 'http://www.hkpma.com',
    '塑胶原料商会': 'http://www.hkpmsa.org.hk',
    '表厂商会': 'http://www.tmhk.net/index.html',
    '创新科技及制造业联合总会': 'https://www.fitmi.org.hk',
    '铸造成立会': 'http://www.foundry.org.hk',
    '三维打印协会': 'https://www.hk3dpa.org',
    'VRAR协会': 'https://www.hkavrar.com',
    '中小企业联合会': 'http://www.hksme.hk',
    '香港中华厂商联合会': 'http://www.cma.org.hk',
    '工业设计师协会': 'https://iea.org.hk/',
}
PH = re.compile(r'(?<!\d)(?:[23569]\d{3}[\s\-]\d{4}|[23569]\d{7})(?!\d)')
MEMBER_WORD = re.compile(r'member|會員|会员|名錄|名录|directory', re.I)


def probe(name, base):
    try:
        r = requests.get(base, headers=H, timeout=25, verify=False)
        r.encoding = r.apparent_encoding or 'utf-8'
        t = r.text
        soup = BeautifulSoup(t, 'lxml')
        # 找会员名录相关链接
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
        print(f'[{code!s}] {name}: 首页电话{nph} 会员链接{len(links)}')
        for txt, u in links[:4]:
            print(f'     {txt} -> {u}')
