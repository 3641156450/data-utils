# -*- coding: utf-8 -*-
"""
harvest_europages.py — Europages 香港供应商采集（源 3）

路线: europages.co.uk /companies/hong kong.html 分页, 页面内嵌 application/json
含公司名+电话。直连会被 bot challenge(202) 拦, 被拦时:
  - 未加 --proxy: 报错退出(退出码 2), 提示先启动 mihomo
  - 加了 --proxy: 走 http://127.0.0.1:7890 (mihomo)

特性:
  - 分页断点(state), 每晚按 --max-pages 慢慢往前翻 = 增长式
  - TLS 指纹伪装(curl_cffi chrome)
  - 重试退避 + 限速
  - 源头剔除无电话条目

用法:
  python harvest_europages.py                   # 直连尝试
  python harvest_europages.py --proxy           # 走 mihomo 7890
  python harvest_europages.py --max-pages 40    # 本次最多翻 40 页(默认 30)
  python harvest_europages.py --start-page 0    # 从第 0 页重新开始

输出: data/europages_records.jsonl  每行: {key, name, phone, email, url}
退出码: 0=成功 | 2=被拦/失败 | 1=内部异常
"""
import argparse
import datetime
import json
import os
import re
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
JSONL = os.path.join(DATA, 'europages_records.jsonl')
STATE = os.path.join(DATA, 'state_europages.json')
LIST_URL = 'https://www.europages.co.uk/companies/hong%20kong.html'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36'
PAGE_SLEEP = 3.0
RETRY = 3
PHONE_MIN = re.compile(r'(\+?852[-\s]?)?[2-9]\d{3}[-\s]?\d{4}')


def load_state():
    if os.path.exists(STATE):
        with open(STATE, encoding='utf-8') as f:
            return json.load(f)
    return {'next_page': 0, 'seen': [], 'days': {}}


def save_state(st):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, STATE)


def make_session(proxy):
    from curl_cffi import requests as cr
    s = cr.Session(impersonate='chrome')
    if proxy:
        s.proxies = {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
    return s


def fetch_page(s, url):
    last = None
    for attempt in range(RETRY):
        try:
            r = s.get(url, headers={'User-Agent': UA}, timeout=40)
            if r.status_code == 200:
                return r.text
            last = f'HTTP {r.status_code} len={len(r.text)}'
            if r.status_code in (202, 403, 429):
                time.sleep(20 * (attempt + 1))
                continue
            time.sleep(5 * (attempt + 1))
        except Exception as e:
            last = f'{type(e).__name__}: {str(e)[:60]}'
            time.sleep(8 * (attempt + 1))
    print(f'  [放弃] {url} -> {last}', flush=True)
    return None


INLINE_RE = re.compile(r'<script type="application/json"[^>]*>(.*?)</script>', re.S)


def walk_phones(o, out):
    """递归找含 name/phone 的节点"""
    if isinstance(o, dict):
        name = None
        phone = None
        for k, v in o.items():
            kl = k.lower()
            if kl in ('name', 'companyname', 'company_name') and isinstance(v, str):
                name = v.strip()
            if kl in ('phone', 'phonenumber', 'phone_number', 'telephone') and isinstance(v, str):
                if v.strip():
                    phone = v.strip()
        if name and phone:
            out.append((name, phone))
        for v in o.values():
            walk_phones(v, out)
    elif isinstance(o, list):
        for v in o:
            walk_phones(v, out)


def parse_page(html):
    """从页面内嵌 JSON 抽 (name, phone); 顺便抓翻页线索"""
    comps = []
    for m in INLINE_RE.findall(html):
        try:
            data = json.loads(m)
        except Exception:
            continue
        walk_phones(data, comps)
    if not comps:
        # 兜底: 直接扫 JSON 里的电话字符串(经验: EP 内联 JSON 有 phone 字段)
        for m in INLINE_RE.findall(html):
            for nm, ph in re.findall(r'"(?:companyName|name)"\s*:\s*"([^"]{3,90})"[^}]{0,600}?"(phone|telephone)"\s*:\s*"([^"]{8,25})"', m):
                comps.append((nm, ph))
    return comps


def main():
    ap = argparse.ArgumentParser(description='Europages 香港供应商采集')
    ap.add_argument('--proxy', action='store_true', help='走 mihomo 127.0.0.1:7890')
    ap.add_argument('--max-pages', type=int, default=30, help='本次最多翻多少页')
    ap.add_argument('--start-page', type=int, default=-1, help='覆盖断点起始页, -1=用断点')
    args = ap.parse_args()

    os.makedirs(DATA, exist_ok=True)
    st = load_state()
    page = args.start_page if args.start_page >= 0 else st.get('next_page', 0)
    seen = set(st.get('seen', []))

    try:
        s = make_session(args.proxy)
    except ImportError:
        print('[失败] 缺 curl_cffi: pip install curl_cffi')
        return 1

    print(f'[开始] 起始页 {page} | 本次最多 {args.max_pages} 页 | 代理: {"mihomo 7890" if args.proxy else "直连"}')
    n_new = 0
    blocked = False
    fh = open(JSONL, 'a', encoding='utf-8')
    try:
        for i in range(args.max_pages):
            url = LIST_URL if page == 0 else re.sub(r'\.html$', f'-{page}.html', LIST_URL)
            # EP 分页格式可能是 /companies/hong kong-2.html 或 ?page=2, 两种都试
            html = fetch_page(s, url)
            if html is None and page > 0:
                url2 = f'{LIST_URL}?page={page + 1}'
                html = fetch_page(s, url2)
            if html is None:
                blocked = True
                break
            if len(html) < 5000:
                print(f'  页 {page}: 返回过短({len(html)}b), 可能到底或被拦, 停止')
                break
            comps = parse_page(html)
            added = 0
            for name, phone in comps:
                if not PHONE_MIN.search(phone.replace(' ', '')):
                    continue
                key = f'{name}|{re.sub(r"\\D", "", phone)[-8:]}'
                if key in seen:
                    continue
                seen.add(key)
                rec = {'key': key, 'name': name[:120], 'phone': phone,
                       'email': '', 'url': LIST_URL}
                fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
                added += 1
            n_new += added
            print(f'  页 {page}: 候选 {len(comps)} -> 新增 {added}', flush=True)
            st['next_page'] = page + 1
            st['seen'] = list(seen)[-50000:]
            if (i + 1) % 5 == 0:
                save_state(st)
            page += 1
            time.sleep(PAGE_SLEEP)
    finally:
        fh.close()
        save_state(st)
        if blocked:
            print('[被拦] 直连 challenge 且未走代理 / 代理也失败。'
                  '启动 mihomo(桌面 mihomo-proxy 目录)后加 --proxy 重跑, 任务可续断点。')
            return 2
    print(f'[完成] 新增 {n_new} 条 -> {JSONL} | 断点 next_page={st["next_page"]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
