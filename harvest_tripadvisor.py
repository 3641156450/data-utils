# -*- coding: utf-8 -*-
"""
harvest_tripadvisor.py — TripAdvisor 香港餐厅/景点商户采集(源 4, 反爬: Cloudflare)

破解要点:
  - curl_cffi safari184 浏览器指纹 + zh-HK 语言头, 直连过 Cloudflare
  - 电话直接在列表页 ItemList JSON-LD 里(name+telephone+url 成对), 无需抓详情页
  - 分页 /Restaurants-g294217-oa{offset}-Hong_Kong.html, 每页 30 家
  - 串行限速 + 失败退避重试 + 页级断点(state), 全源约 700 页

用法:
  python harvest_tripadvisor.py                     # 餐厅全量(断点续采)
  python harvest_tripadvisor.py --max-pages 5       # 测试: 最多 5 页
  python harvest_tripadvisor.py --sleep 2.5         # 加大限速间隔
  python harvest_tripadvisor.py --category attractions   # 景点/活动商家
  python harvest_tripadvisor.py --reset             # 清断点重采

输出: data/tripadvisor_records.jsonl  每行: {key, name, phone, email, cuisine, url}
退出码: 0=成功 | 2=连续多次被拦(建议 --proxy 或调大 --sleep) | 1=内部异常
"""
import argparse
import datetime
import json
import os
import random
import re
import sys
import time

from curl_cffi import requests as cr

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
JSONL = os.path.join(DATA, 'tripadvisor_records.jsonl')
STATE = os.path.join(DATA, 'state_tripadvisor.json')
UA_LANG = 'zh-HK,zh;q=0.9,en;q=0.8'
GEO = 'g294217'          # 香港
CATS = {'restaurants': ('Restaurants', 'Restaurant_Review'),
        'attractions': ('Attractions', 'Attraction_Review')}
PAGE_SIZE = 30
SLEEP = 1.8              # 每页间隔(秒), 限速礼貌
RETRY = 4
BAN_STREAK = 8           # 连续 N 页非 200/无 ItemList → 判定被拦

CHAIN_BRANDS = re.compile(
    r'(?i)(McDonald|麥當勞|麦当劳|KFC|肯德基|Pizza ?Hut|必勝客|必胜客|Starbucks|星巴克|'
    r'Subway|賽百味|Fairwood|大快活|Café ?de ?Coral|大家樂|大家乐|Maxim|美心|'
    r'Burger ?King|漢堡王|Costa|Pacific ?Coffee|Delifrance|7-?11|Triangle|Café de Coral)')


def load_state():
    if os.path.exists(STATE):
        try:
            with open(STATE, encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def save_state(st):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, STATE)


def std_phone(raw):
    d = re.sub(r'\D', '', str(raw or ''))
    if len(d) == 11 and d.startswith('852'):
        d = d[3:]
    elif len(d) == 12 and d.startswith('00852'):
        d = d[5:]
    if len(d) == 8 and d[0] in '23569':
        return f'+852 {d[:4]} {d[4:]}'
    return ''


def parse_page(html):
    """ItemList JSON-LD → 记录列表"""
    out = []
    for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            d = json.loads(x)
        except Exception:
            continue
        if isinstance(d, dict) and d.get('@type') == 'ItemList':
            for n in d.get('itemListElement', []):
                it = (n or {}).get('item', {})
                if not isinstance(it, dict):
                    continue
                tel = it.get('telephone')
                if not tel:
                    continue
                url = str(it.get('url', ''))
                m = re.search(r'-d(\d+)-', url)
                key = f'TA/d{m.group(1)}' if m else ''
                out.append({'key': key, 'name': str(it.get('name', '')).strip(),
                            'phone': std_phone(tel), 'email': '',
                            'cuisine': str(it.get('servesCuisine', ''))[:80],
                            'url': url.split('?')[0]})
    return out


def fetch(url):
    for attempt in range(RETRY):
        try:
            r = cr.get(url, impersonate='safari184', timeout=30,
                       headers={'accept-language': UA_LANG,
                                'accept': 'text/html,application/xhtml+xml,*/*;q=0.8'})
            return r.status_code, r.text
        except Exception as e:
            wait = 20 * (attempt + 1)
            print(f'  [重试 {attempt + 1}/{RETRY}] {type(e).__name__}, {wait}s', flush=True)
            time.sleep(wait)
    return 0, ''


def main():
    ap = argparse.ArgumentParser(description='TripAdvisor 香港 POI 采集')
    ap.add_argument('--category', default='restaurants', choices=sorted(CATS))
    ap.add_argument('--max-pages', type=int, default=0, help='本次最多采多少页, 0=采到末页')
    ap.add_argument('--sleep', type=float, default=SLEEP, help=f'每页间隔秒数, 默认 {SLEEP}')
    ap.add_argument('--reset', action='store_true', help='清断点重采')
    args = ap.parse_args()

    os.makedirs(DATA, exist_ok=True)
    st = load_state()
    cat = args.category
    done_pages = set(st.get(f'done_{cat}', []))
    if args.reset:
        done_pages = set()
    seen_keys = set(st.get('seen_keys', []))

    list_seg, _ = CATS[cat]
    n_new, bad_streak, pages_this_run = 0, 0, 0
    fh = open(JSONL, 'a', encoding='utf-8')
    try:
        offset = 0
        while True:
            if args.max_pages and pages_this_run >= args.max_pages:
                print(f'[停止] 达到 --max-pages={args.max_pages}', flush=True)
                break
            page_no = offset // PAGE_SIZE   # 0 基
            if page_no in done_pages:
                offset += PAGE_SIZE
                page_no = offset // PAGE_SIZE
                continue
            url = f'https://www.tripadvisor.com.hk/{list_seg}-{GEO}-Hong_Kong.html'
            if offset:
                url = f'https://www.tripadvisor.com.hk/{list_seg}-{GEO}-oa{offset}-Hong_Kong.html'
            code, html = fetch(url)
            if code != 200 or not html:
                bad_streak += 1
                print(f'[页 {page_no}] HTTP {code} ({bad_streak}/{BAN_STREAK})', flush=True)
                if bad_streak >= BAN_STREAK:
                    print('[被拦] 连续多页失败, 中止本次(断点已存, 可 --proxy 或加 --sleep 续)', flush=True)
                    return 2
                time.sleep(30)
                continue
            rows = parse_page(html)
            is_challenge = ('cf-chl' in html or 'Just a moment' in html
                            or 'challenge-platform' in html or len(html) < 100000)
            if is_challenge and not rows:
                # 被拦页: 不记断点, 等待后重试同页
                bad_streak += 1
                print(f'[页 {page_no}] 疑似挑战页, 等待重试 ({bad_streak}/{BAN_STREAK})', flush=True)
                if bad_streak >= BAN_STREAK:
                    print('[被拦] 连续多页失败, 中止本次(断点已存, 可 --proxy 或加 --sleep 续)', flush=True)
                    return 2
                time.sleep(30)
                continue
            added = 0
            for rec in rows:
                if not rec['key'] or not rec['name'] or not rec['phone']:
                    continue
                if CHAIN_BRANDS.search(rec['name']):
                    continue
                if rec['key'] in seen_keys:
                    continue
                seen_keys.add(rec['key'])
                fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
                added += 1
            if not rows or added == 0:
                # 空页 or 超界重复页(TA 分页失效时返回重复内容): 连续计数, 视为采尽
                bad_streak += 1
                print(f'[页 {page_no}] 记录 {len(rows)} 但新增 0 (采尽计数 {bad_streak}/{BAN_STREAK})', flush=True)
                if bad_streak >= BAN_STREAK:
                    print('[采尽] 连续空页/重复页, 判定到达末页, 正常收工', flush=True)
                    return 0
                done_pages.add(page_no)
                st[f'done_{cat}'] = sorted(done_pages)[-20000:]
                save_state(st)
                offset += PAGE_SIZE
                continue
            bad_streak = 0
            n_new += added
            done_pages.add(page_no)
            pages_this_run += 1
            st[f'done_{cat}'] = sorted(done_pages)[-20000:]
            st['seen_keys'] = list(seen_keys)[-200000:]
            save_state(st)
            print(f'[页 {page_no}] {len(rows)} 家带电话, 新增 {added}, 累计 {n_new}', flush=True)
            offset += PAGE_SIZE
            time.sleep(args.sleep + random.uniform(0, 0.6))
    finally:
        fh.close()
    print(f'[完成] 本次 {pages_this_run} 页, 新增 {n_new} 条 -> {JSONL}', flush=True)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:
        import traceback
        print(f'[异常] {type(e).__name__}: {e}', flush=True)
        traceback.print_exc()
        sys.exit(1)
