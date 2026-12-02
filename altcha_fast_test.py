# -*- coding: utf-8 -*-
"""ALTCHA 多进程快速求解 + cookie 跨会话复用测试"""
import base64, hashlib, json, multiprocessing as mp, struct, time, warnings
from urllib.parse import quote
warnings.filterwarnings('ignore')
from curl_cffi import requests as creq

PX = {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
CHALLENGE_URL = 'https://challenge.getops.io/challenge/'


def worker_chunk(args):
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


def solve_fast(ch, procs):
    chunk = 2000
    with mp.Pool(procs) as pool:
        for base in range(0, 50_000_000, chunk * procs):
            chunks = [(ch, base + i * chunk, base + (i + 1) * chunk) for i in range(procs)]
            for r in pool.imap_unordered(worker_chunk, chunks):
                if r is not None:
                    pool.terminate()
                    return r
    return None


def build_payload(ch, counter):
    p = ch['parameters']
    nonce = bytes.fromhex(p['nonce'])
    salt = bytes.fromhex(p['salt'])
    prefix = bytes.fromhex(p['keyPrefix'].lower())
    cost, keylen = p['cost'], p.get('keyLength', 32)
    key = hashlib.pbkdf2_hmac('sha256', nonce + struct.pack('>I', counter), salt, cost, keylen)
    sol = {'counter': counter, 'derivedKey': key.hex(), 'time': 1000}
    return base64.b64encode(json.dumps({
        'challenge': {'parameters': p, 'signature': ch['signature']},
        'solution': sol,
    }, separators=(',', ':')).encode()).decode()


if __name__ == '__main__':
    procs = max(1, (mp.cpu_count() or 8) - 1)
    print('cores:', mp.cpu_count(), 'procs:', procs, flush=True)
    urls = [l.strip() for l in open('data/hotfrog_urls_1.txt', encoding='utf-8')]
    sA = creq.Session(impersonate='chrome')
    r = sA.get(urls[40300], timeout=30, verify=False, proxies=PX)
    t0 = time.time()
    ch = sA.get(CHALLENGE_URL, timeout=30, verify=False, proxies=PX).json()
    c = solve_fast(ch, procs)
    print(f'counter={c} solve={time.time()-t0:.1f}s', flush=True)
    payload = build_payload(ch, c)
    rA = sA.get(urls[40300] + '?altcha=' + quote(payload, safe=''), timeout=30, verify=False, proxies=PX)
    print('A clear:', rA.status_code, flush=True)
    sB = creq.Session(impersonate='chrome')
    for ck in sA.cookies.jar:
        sB.cookies.set(ck.name, ck.value, domain=ck.domain, path=ck.path)
    rB = sB.get(urls[40400], timeout=30, verify=False, proxies=PX)
    print('B with copied cookies:', rB.status_code, 'phones' if 'telephone' in rB.text else '', flush=True)
