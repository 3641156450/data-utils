# -*- coding: utf-8 -*-
"""
Kompass HK 采集器 (DataDome 反爬)
通过本机 Edge 有头模式 + 代理过 DataDome JS 挑战, 从行业/子分类列表页的
JSON-LD (mainEntity.itemListElement) 直接提取 name+telephone+address+url。

依赖: playwright (channel='msedge'), mihomo 代理 (127.0.0.1:7890, 意大利节点已验证放行)
队列: kompass_sm_activity.txt (sitemap activity, 10447 URL)
断点: state_kompass.json (done_pages) + data/kompass_records.jsonl

用法:
  python harvest_kompass.py                    # 按队列续采
  python harvest_kompass.py --max-pages 50     # 限页测试
  python harvest_kompass.py --only-major       # 只采 15 个大行业页
  python harvest_kompass.py --headless-fail-restart N  # 连续 N 页失败自动重启浏览器
退出码: 0=正常收工/队列完成 | 1=内部异常
"""
import argparse
import datetime
import json
import os
import random
import re
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
QUEUE_FILE = os.path.join(BASE, 'kompass_sm_activity.txt')
JSONL = os.path.join(DATA, 'kompass_records.jsonl')
STATE = os.path.join(BASE, 'state_kompass.json')
PROXY = 'http://127.0.0.1:7890'
HOME = 'https://hk.kompass.com/'
BAN_SLUG = ('education', 'training', 'school', 'university', 'college',
            'medical', 'hospital', 'clinic', 'pharma', 'legal', 'law',
            'lawyer', 'church', 'temple', 'religion', 'religious', 'parking',
            'finance', 'bank', 'insurance', 'secretaria', 'association',
            'society', 'chamber')

MAJOR = [f'https://hk.kompass.com/x/producer/s/{slug}/{n:02d}/'
         for slug, n in [
             ('agriculture-food', 1), ('minerals', 2), ('energy-environment', 3),
             ('chemicals-pharmaceuticals-plastics', 4),
             ('textiles-clothing-leather-watchmaking-jewellery', 5),
             ('metals-machinery-engineering', 6), ('paper-printing-publishing', 7),
             ('electrical-electronics-optical', 8), ('construction', 9),
             ('transport-logistics', 10), ('business-services', 11),
             ('it-internet-r-d', 12), ('retail-traders', 13),
             ('leisure-tourism', 15)]]


def now():
    return datetime.datetime.now().strftime('%H:%M:%S')


def log(msg):
    print(f'[{now()}] {msg}', flush=True)


def load_state():
    if os.path.exists(STATE):
        try:
            with open(STATE, encoding='utf-8') as f:
                st = json.load(f)
                st.setdefault('done', [])
                st.setdefault('seen_keys', [])
                return st
        except Exception:
            pass
    return {'done': [], 'seen_keys': []}


def save_state(st):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, STATE)


def load_seen_keys():
    keys = set()
    if os.path.exists(JSONL):
        with open(JSONL, encoding='utf-8') as f:
            for line in f:
                try:
                    keys.add(json.loads(line)['key'])
                except Exception:
                    continue
    return keys


def queue_urls(only_major):
    if only_major:
        return MAJOR
    if not os.path.exists(QUEUE_FILE):
        log(f'[队列] {QUEUE_FILE} 不存在, 先跑 sitemap 抓取')
        return MAJOR
    urls = [x.strip() for x in open(QUEUE_FILE, encoding='utf-8') if x.strip()]
    # 行业禁项预过滤: URL slug 命中即跳过 (筛端仍会兜底)
    out = []
    for u in urls:
        low = u.lower()
        if any(b in low for b in ('education', 'training-organisations', '/s/education')):
            continue
        out.append(u)
    # 大行业置顶优先
    major_set = set(MAJOR)
    return [u for u in MAJOR] + [u for u in out if u not in major_set]


def parse_jsonl_items(html):
    """从页面 JSON-LD 提取公司条目"""
    out = []
    for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            d = json.loads(x)
        except Exception:
            continue
        me = d.get('mainEntity') or d
        els = me.get('itemListElement') or []
        for e in els:
            it = e.get('item') if isinstance(e, dict) else None
            if not isinstance(it, dict):
                continue
            tel = it.get('telephone')
            if not tel:
                continue
            url = it.get('url', '')
            m = re.search(r'/c/[a-z0-9-]+/(hknkc[a-z0-9]+|hk\d+)/', url)
            key = m.group(1) if m else url
            addr = it.get('address') or {}
            out.append({
                'key': key,
                'name': it.get('name', ''),
                'phone': tel,
                'addr': str(addr.get('addressLocality', '')),
                'desc': (it.get('description') or '')[:150],
                'url': url,
            })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--max-pages', type=int, default=0, help='本次最多采多少页; 0=队列走完')
    ap.add_argument('--sleep', type=float, default=2.5, help='页间基础延时(秒)')
    ap.add_argument('--only-major', action='store_true', help='只采 15 个大行业页')
    ap.add_argument('--no-proxy', action='store_true')
    args = ap.parse_args()

    os.makedirs(DATA, exist_ok=True)
    st = load_state()
    done = set(st['done'])
    seen = load_seen_keys()
    st['seen_keys'] = list(seen)[-200000:]
    log(f'[断点] 已采页 {len(done)} | 已有记录 {len(seen)}')

    urls = queue_urls(args.only_major)
    todo = [u for u in urls if u not in done]
    log(f'[队列] 本次待采 {len(todo)} 页 (队列总 {len(urls)})')
    if not todo:
        log('[收工] 队列已全部采完')
        return 0

    from playwright.sync_api import sync_playwright

    n_new_total = 0
    pages_done = 0
    fail_streak = 0
    with sync_playwright() as p:
        b = p.chromium.launch(
            channel='msedge', headless=False,
            args=['--disable-blink-features=AutomationControlled',
                  '--proxy-server=' + (None if args.no_proxy else PROXY),
                  '--window-position=3200,3200'])
        ctx = b.new_context(locale='en-US', viewport={'width': 1440, 'height': 900})
        pg = ctx.new_page()
        pg.add_init_script("Object.defineProperty(navigator,'webdriver',{get:()=>undefined})")

        def ensure_ticket():
            """回首页重新过 DataDome"""
            log('[DataDome] 回首页重新过门...')
            pg.goto(HOME, timeout=60000, wait_until='domcontentloaded')
            for _ in range(20):
                time.sleep(3)
                try:
                    pg.wait_for_load_state('domcontentloaded', timeout=3000)
                    if len(pg.content()) > 50000:
                        log('[DataDome] 过门成功')
                        return True
                except Exception:
                    continue
            log('[DataDome] 60s 未过门')
            return False

        def fetch_page(u):
            """导航等 JSON-LD; 返回 (ok, html, reason)"""
            pg.goto(u, timeout=60000, wait_until='domcontentloaded')
            for _ in range(12):
                time.sleep(3)
                try:
                    pg.wait_for_load_state('domcontentloaded', timeout=3000)
                except Exception:
                    pass
                t = pg.content()
                title = pg.title() or ''
                if 'itemListElement' in t and 'telephone' in t:
                    return True, t, ''
                if 'Please contact your local Kompass' in t:
                    return False, t, 'blocked'
                if title.strip().lower() == 'kompass.com' and len(t) < 5000:
                    continue  # DataDome 挑战进行中
            return False, t, 'no-data'

        # 起飞先过门
        if not ensure_ticket():
            log('[失败] 首次过门失败, 退出')
            b.close()
            return 1

        fh = open(JSONL, 'a', encoding='utf-8')
        try:
            for u in todo:
                if args.max_pages and pages_done >= args.max_pages:
                    log(f'[限页] 达到 --max-pages {args.max_pages}')
                    break
                if u in done:
                    continue
                ok, html, why = fetch_page(u)
                if not ok:
                    fail_streak += 1
                    log(f'[页失败] {u[:80]} ({why}) 连败 {fail_streak}')
                    if why == 'blocked' or fail_streak >= 3:
                        if not ensure_ticket():
                            log('[失败] 重过门失败, 中止(断点已存)')
                            break
                        # 重过门后再试一次本页
                        ok, html, why = fetch_page(u)
                        if not ok:
                            done.add(u)
                            pages_done += 1
                            st['done'] = list(done)[-20000:]
                            save_state(st)
                            continue
                else:
                    fail_streak = 0

                rows = parse_jsonl_items(html)
                added = 0
                for r in rows:
                    if not r['key'] or r['key'] in seen:
                        continue
                    seen.add(r['key'])
                    fh.write(json.dumps(r, ensure_ascii=False) + '\n')
                    added += 1
                n_new_total += added
                done.add(u)
                pages_done += 1
                st['done'] = list(done)[-20000:]
                st['seen_keys'] = list(seen)[-200000:]
                save_state(st)
                log(f'[页 {pages_done}] {u.split("kompass.com")[1][:55]} 条目 {len(rows)} 新增 {added} 累计 {n_new_total}')
                fh.flush()
                time.sleep(args.sleep + random.uniform(0, 1.5))
        except Exception as e:
            log(f'[异常] {type(e).__name__}: {str(e)[:200]} (断点已存, 可重跑续采)')
            import traceback
            traceback.print_exc()
            rc = 1
        else:
            rc = 0
        finally:
            fh.close()
            b.close()
    log(f'[汇总] 本次采 {pages_done} 页, 新增 {n_new_total} 条')
    return rc


if __name__ == '__main__':
    sys.exit(main())
