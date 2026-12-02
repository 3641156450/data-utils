# -*- coding: utf-8 -*-
"""
SiteB RG xxx (DataDome xx)
xxxx Edge xxxx + xxx DataDome JS xx, xxx/xxxxxxx
JSON-LD (mainEntity.itemListElement) xxxx name+telephone+address+url。

xx: playwright (channel='msedge'), mihomo xx (127.0.0.1:7890, xxxxxxxxxx)
xx: siteB_sm_activity.txt (sitemap activity, 10447 URL)
xx: state_siteB.json (done_pages) + data/siteB_records.jsonl

xx:
  python harvest_siteB.py                    # xxxxx
  python harvest_siteB.py --max-pages 50     # xxxx
  python harvest_siteB.py --only-major       # xx 15 xxxxx
  python harvest_siteB.py --headless-fail-restart N  # xx N xxxxxxxxxx
xxx: 0=xxxx/xxxx | 1=xxxx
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
QUEUE_FILE = os.path.join(BASE, 'siteB_sm_activity.txt')
JSONL = os.path.join(DATA, 'siteB_records.jsonl')
STATE = os.path.join(BASE, 'state_siteB.json')
PROXY = 'http://127.0.0.1:7890'
HOME = 'https://rg.siteB.com/'
BAN_SLUG = ('education', 'training', 'school', 'university', 'college',
            'medical', 'hospital', 'clinic', 'pharma', 'legal', 'law',
            'lawyer', 'church', 'temple', 'religion', 'religious', 'parking',
            'finance', 'bank', 'insurance', 'secretaria', 'association',
            'society', 'chamber')

MAJOR = [f'https://rg.siteB.com/x/producer/s/{slug}/{n:02d}/'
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
        log(f'[xx] {QUEUE_FILE} xxx, xx sitemap xx')
        return MAJOR
    urls = [x.strip() for x in open(QUEUE_FILE, encoding='utf-8') if x.strip()]
#
    out = []
    for u in urls:
        low = u.lower()
        if any(b in low for b in ('education', 'training-organisations', '/s/education')):
            continue
        out.append(u)
#
    major_set = set(MAJOR)
    return [u for u in MAJOR] + [u for u in out if u not in major_set]


def parse_jsonl_items(html):
    """xxx JSON-LD xxcompanyxx"""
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
            m = re.search(r'/c/[a-z0-9-]+/(hknkc[a-z0-9]+|rg\d+)/', url)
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
    ap.add_argument('--max-pages', type=int, default=0, help='xxxxxxxx; 0=xxxx')
    ap.add_argument('--sleep', type=float, default=2.5, help='xxxxxx(x)')
    ap.add_argument('--only-major', action='store_true', help='xx 15 xxxxx')
    ap.add_argument('--no-proxy', action='store_true')
    args = ap.parse_args()

    os.makedirs(DATA, exist_ok=True)
    st = load_state()
    done = set(st['done'])
    seen = load_seen_keys()
    st['seen_keys'] = list(seen)[-200000:]
    log(f'[xx] xxx {len(done)} | xxxx {len(seen)}')

    urls = queue_urls(args.only_major)
    todo = [u for u in urls if u not in done]
    log(f'[xx] xxxx {len(todo)} x (xxx {len(urls)})')
    if not todo:
        log('[xx] xxxxxxx')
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
            """xxxxxx DataDome"""
            log('[DataDome] xxxxxxx...')
            pg.goto(HOME, timeout=60000, wait_until='domcontentloaded')
            for _ in range(20):
                time.sleep(3)
                try:
                    pg.wait_for_load_state('domcontentloaded', timeout=3000)
                    if len(pg.content()) > 50000:
                        log('[DataDome] xxxx')
                        return True
                except Exception:
                    continue
            log('[DataDome] 60s xxx')
            return False

        def fetch_page(u):
            """xxx JSON-LD; xx (ok, html, reason)"""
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
                if 'Please contact your local SiteB' in t:
                    return False, t, 'blocked'
                if title.strip().lower() == 'siteB.com' and len(t) < 5000:
                    continue  # DataDome xxxxx
            return False, t, 'no-data'

#
        if not ensure_ticket():
            log('[xx] xxxxxx, xx')
            b.close()
            return 1

        fh = open(JSONL, 'a', encoding='utf-8')
        try:
            for u in todo:
                if args.max_pages and pages_done >= args.max_pages:
                    log(f'[xx] xx --max-pages {args.max_pages}')
                    break
                if u in done:
                    continue
                ok, html, why = fetch_page(u)
                if not ok:
                    fail_streak += 1
                    log(f'[xxx] {u[:80]} ({why}) xx {fail_streak}')
                    if why == 'blocked' or fail_streak >= 3:
                        if not ensure_ticket():
                            log('[xx] xxxxx, xx(xxxx)')
                            break
#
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
                log(f'[x {pages_done}] {u.split("siteB.com")[1][:55]} xx {len(rows)} xx {added} xx {n_new_total}')
                fh.flush()
                time.sleep(args.sleep + random.uniform(0, 1.5))
        except Exception as e:
            log(f'[xx] {type(e).__name__}: {str(e)[:200]} (xxxx, xxxxx)')
            import traceback
            traceback.print_exc()
            rc = 1
        else:
            rc = 0
        finally:
            fh.close()
            b.close()
    log(f'[xx] xxx {pages_done} x, xx {n_new_total} x')
    return rc


if __name__ == '__main__':
    sys.exit(main())
