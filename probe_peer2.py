# -*- coding: utf-8 -*-
"""深挖: OSM全量提取 + TradeKey公司页 + asiaxpat分类页"""
import requests, re, warnings, json
from concurrent.futures import ThreadPoolExecutor, as_completed
warnings.filterwarnings('ignore')
H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36',
     'Accept-Language': 'zh-HK,zh;q=0.9,en;q=0.8'}
PH = re.compile(r'(?<!\d)(?:[23569]\d{3}[\s\-]\d{4}|[23569]\d{7})(?!\d)')

# ---- 1. OSM 全量 ----
try:
    q = '''[out:json][timeout:180];
(
 node["phone"](22.15,113.82,22.57,114.41);
 node["contact:phone"](22.15,113.82,22.57,114.41);
 way["phone"](22.15,113.82,22.57,114.41);
 way["contact:phone"](22.15,113.82,22.57,114.41);
);
out center tags;'''
    r = requests.post('https://overpass-api.de/api/interpreter', data=q, headers=H, timeout=200)
    d = r.json()
    els = d.get('elements', [])
    print('[OSM] elements:', len(els))
    open('data/osm_raw.json', 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False))
    # 分类统计
    from collections import Counter
    c = Counter()
    for e in els:
        t = e.get('tags', {})
        cat = t.get('craft') or t.get('shop') or t.get('office') or t.get('industrial') or t.get('man_made') or t.get('amenity') or t.get('tourism') or 'other'
        c[cat] += 1
    for k, v in c.most_common(40):
        print(f'   {v:4d} {k}')
except Exception as e:
    print('[OSM] ERR', str(e)[:120])

# ---- 2. TradeKey 公司详情页 ----
try:
    r = requests.get('https://www1.tradekey.com/products/browse-hong-kong-suppliers.html', headers=H, timeout=30, verify=False)
    t = r.text
    links = set(re.findall(r'href="(https?://[^"]*(?:company|supplier|member)[^"]*)"', t, re.I))
    links = {l for l in links if 'tradekey' in l}
    print('[TradeKey] company links:', len(links), list(links)[:3])
    if links:
        l0 = sorted(links)[0]
        r2 = requests.get(l0, headers=H, timeout=30, verify=False)
        ph = set(x.replace(' ', '').replace('-', '') for x in PH.findall(r2.text))
        print(f'[TradeKey] sample {l0[:80]} -> {r2.status_code} phones{len(ph)}')
except Exception as e:
    print('[TradeKey] ERR', str(e)[:100])

# ---- 3. asiaxpat 分类页 ----
try:
    r = requests.get('https://hongkong.asiaxpat.com/directories/professional-services', headers=H, timeout=30, verify=False)
    r.encoding = r.apparent_encoding or 'utf-8'
    t = r.text
    subs = sorted(set(re.findall(r'href="(/directories/[^"]+)"', t)))
    print('[asiaxpat] subcategories:', len(subs))
    def grab(s):
        try:
            rr = requests.get('https://hongkong.asiaxpat.com' + s, headers=H, timeout=25, verify=False)
            rr.encoding = rr.apparent_encoding or 'utf-8'
            ph = set(x.replace(' ', '').replace('-', '') for x in PH.findall(rr.text))
            return (s, rr.status_code, len(ph))
        except Exception:
            return (s, 'ERR', 0)
    with ThreadPoolExecutor(max_workers=6) as ex:
        for f in as_completed([ex.submit(grab, s) for s in subs[:20]]):
            s, st, ph = f.result()
            print(f'   [{st}] {s[:70]} phones{ph}')
except Exception as e:
    print('[asiaxpat] ERR', str(e)[:100])
print('DONE')
