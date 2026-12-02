# -*- coding: utf-8 -*-
"""HotFrog HK 企业目录采集器
- 从 sitemap 拿全量企业 URL, 逐页抓 JSON-LD(name/telephone/email/address)
- 并发 + 重试 + 限速 + JSONL 增量落盘 + 断点续采
用法:
  python harvest_hotfrog.py --download-lists           # 下载全部企业 sitemap
  python harvest_hotfrog.py --workers 25               # 采集(默认续采全部列表)
  python harvest_hotfrog.py --start 0 --end 50000      # 指定区间
"""
import argparse, base64, gzip, hashlib, json, os, re, struct, sys, threading, time, warnings
warnings.filterwarnings('ignore')
from urllib.parse import quote
from curl_cffi import requests as creq

ALTCHA_URL = 'https://challenge.getops.io/challenge/'
ALTCHA_TTL = 110  # challenge 有效期约128s, 留安全余量

def _altcha_chunk(args):
    """子进程: 在 [start,end) 区间找 counter"""
    ch, start, end = args
    p = ch['parameters']
    nonce = bytes.fromhex(p['nonce'])
    salt = bytes.fromhex(p['salt'])
    prefix = bytes.fromhex(p['keyPrefix'].lower())
    cost, keylen = p['cost'], p.get('keyLength', 32)
    for c in range(start, end):
        if hashlib.pbkdf2_hmac('sha256', nonce + struct.pack('>I', c), salt, cost, keylen).startswith(prefix):
            return c
    return None

def altcha_solve_fast(ch, procs=None):
    procs = procs or max(1, (os.cpu_count() or 8) - 1)
    chunk = 2000
    with __import__('multiprocessing').Pool(procs) as pool:
        for base in range(0, 50_000_000, chunk * procs):
            chunks = [(ch, base + i * chunk, base + (i + 1) * chunk) for i in range(procs)]
            for r in pool.imap_unordered(_altcha_chunk, chunks):
                if r is not None:
                    pool.terminate()
                    return r, 0.0
    return None, 0.0

def altcha_payload(ch, counter):
    p = ch['parameters']
    key = hashlib.pbkdf2_hmac('sha256', bytes.fromhex(p['nonce']) + struct.pack('>I', counter),
                              bytes.fromhex(p['salt']), p['cost'], p.get('keyLength', 32))
    sol = {'counter': counter, 'derivedKey': key.hex(), 'time': 1000}
    return base64.b64encode(json.dumps({
        'challenge': {'parameters': p, 'signature': ch['signature']},
        'solution': sol,
    }, separators=(',', ':')).encode()).decode()

# 全局共享清关状态: 一次解题, 全线程复用 cookie
CLEAR_LOCK = threading.Lock()
CLEAR_COOKIE = {'t': 0.0, 'cookies': []}

def refresh_clearance(sess, sample_url):
    """403 时解题清关, cookie 存入全局供所有线程复用"""
    with CLEAR_LOCK:
        if time.time() - CLEAR_COOKIE['t'] < 60:
            fresh = CLEAR_COOKIE['cookies']
        else:
            ch = sess.get(ALTCHA_URL, timeout=30, verify=False).json()
            counter, _ = altcha_solve_fast(ch)
            if counter is None:
                return False
            payload = altcha_payload(ch, counter)
            sep = '&' if '?' in sample_url else '?'
            r = sess.get(sample_url + sep + 'altcha=' + quote(payload, safe=''), timeout=40, verify=False)
            if r.status_code != 200:
                return False
            fresh = [(c.name, c.value, c.domain, c.path) for c in sess.cookies.jar]
            CLEAR_COOKIE['t'] = time.time()
            CLEAR_COOKIE['cookies'] = fresh
    for name, value, domain, path in fresh:
        sess.cookies.set(name, value, domain=domain, path=path)
    return True

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
PX = {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
SITEMAP_INDEX = 'https://www.hotfrog.hk/sitemap.xml'
SITEMAP_ASSET = 'https://hfassets.localboard.io/sitemaps/www.hotfrog.hk/'
LIST1 = os.path.join(DATA, 'hotfrog_urls_1.txt')
LIST2 = os.path.join(DATA, 'hotfrog_urls_2.txt')
OUT = os.path.join(DATA, 'hotfrog_records.jsonl')
PHONE_RE = re.compile(r'^\+?852([23569]\d{7})$')
LD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
CNT = {'ok': 0, 'phone': 0, 'fail': 0, 'skip': 0}
LOCK = threading.Lock()
T0 = time.time()

def download_lists():
    os.makedirs(DATA, exist_ok=True)
    r = creq.get(SITEMAP_INDEX, impersonate='chrome', timeout=60, verify=False)
    subs = [s for s in re.findall(r'<loc>([^<]+)</loc>', r.text) if 'companies' in s]
    print('company sitemaps:', subs)
    for i, s in enumerate(subs, 1):
        r = creq.get(s, impersonate='chrome', timeout=120, verify=False)
        data = gzip.decompress(r.content).decode('utf-8', errors='ignore')
        urls = re.findall(r'<loc>([^<]+)</loc>', data)
        path = LIST1 if i == 1 else LIST2
        open(path, 'w', encoding='utf-8').write('\n'.join(urls))
        print(f'  saved {len(urls)} urls -> {os.path.basename(path)}')

def load_urls():
    urls = []
    for p in (LIST1, LIST2):
        if os.path.exists(p):
            urls += [u.strip() for u in open(p, encoding='utf-8') if u.strip()]
    return urls

def done_keys():
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT, encoding='utf-8'):
            try:
                done.add(json.loads(line)['url'])
            except Exception:
                pass
    return done

def parse_page(t, url):
    recs = []
    for blk in LD_RE.findall(t):
        try:
            d = json.loads(blk)
        except Exception:
            continue
        items = d if isinstance(d, list) else [d]
        # @graph 数组里的实体也要进
        for d in list(items):
            if isinstance(d, dict) and '@graph' in d:
                items += [x for x in d['@graph'] if isinstance(x, dict)]
        for d in items:
            if not isinstance(d, dict):
                continue
            name = d.get('name', '')
            tels = d.get('telephone') or []
            emails = d.get('email') or []
            addr = d.get('address') or {}
            if not isinstance(tels, list):
                tels = [tels]
            if not isinstance(emails, list):
                emails = [emails]
            street = addr.get('streetAddress', '') if isinstance(addr, dict) else ''
            city = addr.get('addressLocality', '') if isinstance(addr, dict) else ''
            for tel in tels:
                m = PHONE_RE.match(str(tel).replace(' ', '').replace('-', ''))
                if not m:
                    continue
                recs.append({
                    'name': str(name).strip(),
                    'phone': '+852 ' + m.group(1)[:4] + ' ' + m.group(1)[4:],
                    'emails': [e for e in emails if e],
                    'street': str(street).strip(),
                    'city': str(city).strip(),
                    'url': url,
                })
    return recs

def fetch(u, sess):
    for attempt in range(4):
        try:
            r = sess.get(u, timeout=40, verify=False)
            if r.status_code == 200:
                r.encoding = 'utf-8'
                return r.text
            if r.status_code in (404, 410):
                return None
            if r.status_code == 403:
                # ALTCHA 验证页: 全局共享清关(cookie一次解题全线程复用), 再重试
                if refresh_clearance(sess, u):
                    continue
                time.sleep(5 + attempt * 10)
                continue
            time.sleep(2 + attempt * 3)
        except Exception:
            time.sleep(2 + attempt * 3)
    return None

def worker(urls, wid, use_proxy=False):
    kw = {'impersonate': 'chrome'}
    if use_proxy:
        kw['proxies'] = PX
    sess = creq.Session(**kw)
    for u in urls:
        t = fetch(u, sess)
        recs = parse_page(t, u) if t else []
        with LOCK:
            if t is None:
                CNT['fail'] += 1
            elif recs:
                with open(OUT, 'a', encoding='utf-8') as f:
                    for rec in recs:
                        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                CNT['phone'] += len(recs)
                CNT['ok'] += 1
            else:
                # 无电话页面也要落账占位: 否则 done 集不含它, 每次运行都重复抓,
                # 且上层循环的"本源采尽"判定永远失灵
                with open(OUT, 'a', encoding='utf-8') as f:
                    f.write(json.dumps({'url': u, 'nop': 1}, ensure_ascii=False) + '\n')
                CNT['ok'] += 1
            n = CNT['ok'] + CNT['fail']
            if n % 500 == 0:
                el = time.time() - T0
                rate = n / el if el else 0
                eta = (len(urls) * 45 - n) / rate / 60 if rate else 0
                print(f'  progress {n} | with-phone {CNT["phone"]} | fail {CNT["fail"]} | {rate:.1f}/s eta {eta:.0f}min', flush=True)
        time.sleep(0.08)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--download-lists', action='store_true')
    ap.add_argument('--workers', type=int, default=25)
    ap.add_argument('--proxy', action='store_true')
    ap.add_argument('--start', type=int, default=0)
    ap.add_argument('--end', type=int, default=0)
    ap.add_argument('--limit', type=int, default=0, help='本次最多采多少个未采 URL, 0=不限(分批循环用)')
    a = ap.parse_args()
    if a.download_lists:
        download_lists()
        return
    urls = load_urls()
    if a.end:
        urls = urls[a.start:a.end]
    else:
        urls = urls[a.start:]
    done = done_keys()
    todo = [u for u in urls if u not in done]
    if a.limit:
        todo = todo[:a.limit]
    print(f'total urls {len(urls)}, already done {len(done)}, to fetch {len(todo)}')
    if not todo:
        print('nothing to do')
        return
    threads = []
    k = max(1, len(todo) // a.workers)
    for i in range(a.workers):
        chunk = todo[i * k:(i + 1) * k] if i < a.workers - 1 else todo[i * k:]
        if chunk:
            th = threading.Thread(target=worker, args=(chunk, i, a.proxy), daemon=True)
            th.start()
            threads.append(th)
            time.sleep(0.3)
    for th in threads:
        th.join()
    print(f'DONE ok={CNT["ok"]} with-phone={CNT["phone"]} fail={CNT["fail"]} in {time.time()-T0:.0f}s')

if __name__ == '__main__':
    main()
