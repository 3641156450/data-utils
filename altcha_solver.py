# -*- coding: utf-8 -*-
"""ALTCHA v3 (PBKDF2 + keyPrefix) 破解 + hotfrog 清关实测"""
import base64, hashlib, json, struct, time, warnings
from urllib.parse import quote
warnings.filterwarnings('ignore')
from curl_cffi import requests as creq

PX = {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
CHALLENGE_URL = 'https://challenge.getops.io/challenge/'


def solve(ch, max_counter=2_000_000):
    p = ch['parameters']
    assert p['algorithm'] == 'PBKDF2/SHA-256', p['algorithm']
    cost, keylen = p['cost'], p.get('keyLength', 32)
    nonce = bytes.fromhex(p['nonce'])
    salt = bytes.fromhex(p['salt'])
    prefix = bytes.fromhex(p['keyPrefix'].lower())
    t0 = time.time()
    for counter in range(max_counter + 1):
        pw = nonce + struct.pack('>I', counter)
        key = hashlib.pbkdf2_hmac('sha256', pw, salt, cost, keylen)
        if key.startswith(prefix):
            return {'counter': counter, 'derivedKey': key.hex(),
                    'time': max(1, round((time.time() - t0) * 1000))}, time.time() - t0
    return None, time.time() - t0


def get_clearance(url):
    s = creq.Session(impersonate='chrome')
    r = s.get(url, timeout=30, verify=False, proxies=PX)
    if r.status_code == 200:
        return s, r
    ch = s.get(CHALLENGE_URL, timeout=30, verify=False, proxies=PX).json()
    sol, took = solve(ch)
    if sol is None:
        raise RuntimeError('PoW 求解失败')
    print(f'  solved counter={sol["counter"]} in {took:.2f}s')
    payload = base64.b64encode(json.dumps({
        'challenge': {'parameters': ch['parameters'], 'signature': ch['signature']},
        'solution': sol,
    }, separators=(',', ':')).encode()).decode()
    sep = '&' if '?' in url else '?'
    r2 = s.get(url + sep + 'altcha=' + quote(payload, safe=''), timeout=30, verify=False, proxies=PX)
    return s, r2


if __name__ == '__main__':
    urls = [l.strip() for l in open('data/hotfrog_urls_1.txt', encoding='utf-8')]
    u = urls[40000]
    s, r = get_clearance(u)
    print('after altcha:', r.status_code, 'len', len(r.text))
    if r.status_code == 200 and 'telephone' in r.text:
        for i in (40001, 40002, 40100):
            r3 = s.get(urls[i], timeout=30, verify=False, proxies=PX)
            print(f'same session page {i}:', r3.status_code, 'phones' if 'telephone' in r3.text else 'no-phone')
