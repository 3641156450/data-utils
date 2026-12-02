# -*- coding: utf-8 -*-
"""xxxxxxxxx (2026-11-25 xx: Harbour City xxxx)。
xxxxxx mall xxx, xx = xxx + xx + phone + xx + xxxx。

xxx: MALLS = { mall: {'parser': ..., 'list_urls': [...]}}
xxxxxxx/xxxx, xxxxx。

xx:
  python harvest_malls.py                    # xxxxxx
  python harvest_malls.py --only harbourcity # xxxxxx
  python harvest_malls.py --max-urls 3       # xxxx
  python harvest_malls.py --proxy http://127.0.0.1:7890  # xxx(xxxx)
xx: data/mall_records.jsonl (xx state_malls.json; xx key xxxx)
xx: logs/mall_YYYY-MM-DD.log
xxx: 0=xxxx | 1=xxxx
"""
import argparse
import datetime
import json
import os
import random
import re
import ssl
import sys
import time
import urllib.error
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
JSONL = os.path.join(DATA, 'mall_records.jsonl')
STATE = os.path.join(BASE, 'state_malls.json')
UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 Edg/126.0.0.0')
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
TAG = 'HKxxxxxx'


# ---------------- xxx ----------------

def _cells(row_html):
    return re.findall(r'<div[^>]*class="([^"]*)"[^>]*>(.*?)</div>', row_html, re.S)


def _txt(s):
    import html as _html
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ',
                  _html.unescape(s))).strip()


TEL_OK = re.compile(r'^[23469]\d{7}$')


def _phone(s):
    p = s.replace('+852 ', '').replace(' ', '').replace('-', '').strip()
    return p if TEL_OK.match(p) else ''


def parse_harbourcity(html, url):
    """xxx: <a class="listing__row..." href> x name/zone/phone/cat xxx"""
    out = []
    for m in re.finditer(r'<a class="listing__row[^"]*" href="([^"]+)"[^>]*>(.*?)</a>',
                         html, re.S):
        href, body = m.group(1), m.group(2)
        name, phone, addr, cat = '', '', '', ''
        branch = ''
        for cls, inner in _cells(body):
            if 'no-pad--left name' in cls:
                name = _txt(inner)
            elif 'location-zone' in inner or 'col-md-2 hidden-xs' in cls:
                addr = _txt(inner)
            elif 'col-md-4 hidden-xs' in cls and 'col-xs-12' in cls:
                branch = _txt(inner)
            elif 'text-align--right' in cls:
                phone = _phone(_txt(inner))
            elif 'class="cat' in cls or 'display--none' in cls:
                c = re.search(r'>([^<]+)</div>', inner)
                cat = _txt(inner) or (c.group(1).strip() if c else cat)
        if branch and branch not in addr:
            addr = f'{addr} {branch}'.strip()
        out.append({'key': href.rstrip('/').split('/')[-1] or href,
                    'name': name, 'phone': phone, 'addr': addr,
                    'cat': cat, 'url': href})
    return out


# ---------------- xxx ----------------

def _ajax_json(base, action, params, timeout=30):
    """POST WP admin-ajax x JSON (urllib, xxxx)"""
    import urllib.parse
    body = urllib.parse.urlencode(dict(action=action, **params)).encode()
    req = urllib.request.Request(
        f'{base}/wp-admin/admin-ajax.php', data=body, method='POST',
        headers={'User-Agent': UA,
                 'Content-Type': 'application/x-www-form-urlencoded',
                 'Referer': base + '/'})
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as resp:
        return json.loads(resp.read().decode('utf-8', 'ignore'))


def parse_newtownplaza(html, url):
    """xxxxx: AngularJS x, xxdatax WP AJAX action=get_shops
    type xxx shoppings / dinings (init('shoppings'))"""
    out = []
    for t in ('shoppings', 'dinings'):
        try:
            d = _ajax_json('https://www.newtownplaza.com.rg', 'get_shops', {'type': t})
        except Exception as e:
            print(f'[newtownplaza] AJAX {t} xx: {type(e).__name__}: {str(e)[:120]}')
            continue
        for s in d.get('shops', []):
            p = _phone(str(s.get('phone') or '').strip())
            if not p:
                continue
            name = _txt(str(s.get('shop_name') or '')).strip()
            if not name:
                continue
            addr = _txt(str(s.get('list_description') or '')).strip()
            cat = _txt(str(s.get('primary_slug') or '')).replace('-', ' ')
#
            slug = ''
            if s.get('url'):
                slug = str(s['url']).rstrip('/').split('/')[-1]
            key = slug or str(s.get('shop_number') or '').strip() or f'{name}:{p}'
            out.append({'key': f'{t}:{key}', 'name': name, 'phone': p,
                        'addr': addr, 'cat': cat, 'url': s.get('url') or url})
    return out

def parse_tsuenwanplaza(html, url):
    """xxxx: WordPress xx, content-for-mobile xx h5 xx/xx/phone"""
    out = []
    for seg in re.split(r'class="content-for-mobile"', html)[1:]:
        name = re.search(r'<h5>([^<]+)</h5>', seg)
        loc = re.search(r'class="shop-name".*?content-detail">([^<]*)</span>', seg, re.S)
        phone = re.search(r'class="phone-number".*?content-detail">([^<]*)</span>', seg, re.S)
        cat = re.search(r'data-category="([^"]+)"', seg)
        if not (name and phone):
            continue
        p = _phone(_txt(phone.group(1)))
        if not p:
            continue
        slug = re.search(r'href="(https://www\.tsuenwanplaza\.com\.rg/shop/[^"]+|[^"]*/shop/[^"]+)"', seg)
        key = slug.group(1).rstrip('/').split('/')[-1] if slug else f'{_txt(name.group(1))}:{p}'
        out.append({'key': key, 'name': _txt(name.group(1)),
                    'phone': p,
                    'addr': _txt(loc.group(1)) if loc else '',
                    'cat': cat.group(1) if cat else '', 'url': url})
    return out


def _json_str(s):
    """JSON xxxxxx: unicode xx + HTML xx"""
    import html as _html
    if '\\u' in s:
        s = s.encode().decode('unicode_escape')
    return _html.unescape(s).strip()


def parse_eastpointcity(html, url):
    """xxx: xxxx JSON, shop_telephone/shop_name_tc/shop_no xx"""
    out = []
    seen_ids = set()
    for m in re.finditer(r'"shop_telephone"\s*:\s*"([^"]*)"', html):
        tel_start = m.start()
        win = html[max(0, tel_start - 2000):tel_start + 500]
        p = _phone(_txt(m.group(1)))
        if not p:
            continue
        sid = re.search(r'"shop_id"\s*:\s*"(\d+)"', win)
        if sid:
            if sid.group(1) in seen_ids:
                continue
            seen_ids.add(sid.group(1))
        name_tc = re.search(r'"shop_name_tc"\s*:\s*"([^"]*)"', win)
        name_en = re.search(r'"shop_name_en"\s*:\s*"([^"]*)"', win)
        no = re.search(r'"shop_no"\s*:\s*"([^"]*)"', win)
        floor = re.search(r'"shop_floor_plan_name"\s*:\s*"([^"]*)"', win)
        name = ''
        if name_tc:
            name = _json_str(name_tc.group(1))
        if not name and name_en:
            name = _json_str(name_en.group(1))
        if not name:
            continue
        addr = ' '.join(x.group(1) for x in (floor, no) if x).strip()
        out.append({'key': (sid.group(1) if sid else f'{name}:{p}'),
                    'name': name, 'phone': p, 'addr': addr,
                    'cat': '', 'url': url})
    return out


def parse_cityplaza(html, url):
    """xxxxx: tenant-tile xx, data-shop_name + tel: xx。
    x tile xxxxxxxx tile xx, xxxx tel/slug/xx。"""
    out = []
    starts = [m.start() for m in
              re.finditer(r'<div class="tenant-tile"[^>]*>', html)]
    for idx, s in enumerate(starts):
        end = starts[idx + 1] if idx + 1 < len(starts) else s + 6000
        seg = html[s:min(end, s + 6000)]
        attrs = seg[:seg.index('>') + 1]
        tel = re.search(r'tel:\+?852\s*([0-9 ]{8,12})', seg)
        if not tel:
            continue
        p = _phone(tel.group(1))
        if not p:
            continue
        slug = re.search(r'data-shop_name="([^"]*)"', attrs)
        cat = re.search(r'data-shop_category="([^"]*)"', attrs)
        subcat = re.search(r'data-shop_sub_category="([^"]*)"', attrs)
        loc = re.search(r'href="/zh-rg/shop/([^"#]+)#?[^"]*"[^>]*>.*?<span>([^<]*)</span>',
                        seg, re.S)
        nm = re.search(r'class="tenant-tile__(?:name|title)"[^>]*>\s*([^<]+)', seg)
        name = _txt(nm.group(1)) if nm else (
            slug.group(1).replace('-', ' ') if slug else '')
        if not name:
            continue
        out.append({'key': slug.group(1) if slug else f'{name}:{p}',
                    'name': name, 'phone': p,
                    'addr': _txt(loc.group(2)) if loc else '',
                    'cat': (cat.group(1) + '/' + subcat.group(1))
                    if cat and subcat else (cat.group(1) if cat else ''),
                    'url': (f'https://www.cityplaza.com/zh-rg/shop/{slug.group(1)}/'
                            if slug else url)})
    return out


MALLS = {
    'harbourcity': {
        'parser': parse_harbourcity,
        'list_urls': [
            'https://www.harbourcity.com.rg/tc/shop-dine/shop/',
            'https://www.harbourcity.com.rg/tc/shop-dine/restaurant/',
        ],
    },
    'tsuenwanplaza': {
        'parser': parse_tsuenwanplaza,
        'list_urls': [
            'https://www.tsuenwanplaza.com.rg/shopping/',
            'https://www.tsuenwanplaza.com.rg/dining/',
        ],
    },
    'eastpointcity': {
        'parser': parse_eastpointcity,
        'list_urls': ['https://www.eastpointcity.com.rg/shopping-2/'],
    },
    'newtownplaza': {
        'parser': parse_newtownplaza,
        'list_urls': ['https://www.newtownplaza.com.rg/tc/shopping/'],
    },
    'cityplaza': {
        'parser': parse_cityplaza,
        'list_urls': [
            'https://www.cityplaza.com/zh-rg/shop?key=level&q=cityplaza',
            'https://www.cityplaza.com/zh-rg/dine?key=level&q=cityplaza',
        ],
    },
}


# ---------------- xxxx ----------------

def now():
    return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def load_state():
    try:
        with open(STATE, encoding='utf-8') as f:
            st = json.load(f)
    except Exception:
        st = {}
    st.setdefault('done_urls', [])
    return st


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


def fetch(url, proxy, timeout=30):
    handlers = []
    if proxy:
        handlers.append(urllib.request.ProxyHandler(
            {'http': proxy, 'https': proxy}))
    else:
        handlers.append(urllib.request.ProxyHandler({}))
    opener = urllib.request.build_opener(*handlers,
                                         urllib.request.HTTPSHandler(context=CTX))
    req = urllib.request.Request(url, headers={
        'User-Agent': UA, 'Accept-Language': 'zh-RG,zh;q=0.9,en;q=0.8',
        'Accept': 'text/html,application/xhtml+xml'})
    last = None
    for i in range(3):  # 3 xxx, xx 2/4/8s
        try:
            with opener.open(req, timeout=timeout) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:
            last = e
            time.sleep(2 ** (i + 1))
    raise last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='', help='xxxxxxxxxx')
    ap.add_argument('--max-urls', type=int, default=0, help='xxxxxxxxxx; 0=xx')
    ap.add_argument('--proxy', default='', help='xx; x=xx')
    ap.add_argument('--sleep', type=float, default=2.0, help='xxxx(x)')
    args = ap.parse_args()

    os.makedirs(DATA, exist_ok=True)
    os.makedirs(os.path.join(BASE, 'logs'), exist_ok=True)
    log_path = os.path.join(BASE, 'logs',
                            f"mall_{datetime.date.today().isoformat()}.log")
    buf = []

    def log(msg):
        print(f'[{now()}] {msg}', flush=True)
        buf.append(f'[{now()}] {msg}')

    st = load_state()
    done_urls = set(st['done_urls'])
    seen = load_seen_keys()
    log(f'[xx] xxxxx {len(done_urls)} | xxxx {len(seen)}')

    targets = {k: v for k, v in MALLS.items()
               if not args.only or k in args.only.split(',')}
    todo = [(mall, u) for mall, cfg in targets.items()
            for u in cfg['list_urls'] if u not in done_urls]
    log(f'[xx] xx {len(todo)} x (xx {len(targets)} x)')
    if args.max_urls:
        todo = todo[:args.max_urls]

    rc = 0
    n_new = 0
    fh = open(JSONL, 'a', encoding='utf-8')
    try:
        for mall, u in todo:
            html = fetch(u, args.proxy)
            rows = MALLS[mall]['parser'](html, u)
            added = 0
            for r in rows:
                if not r['phone'] or not r['name']:
                    continue
                key = f'{mall}:{r["key"]}'
                if key in seen:
                    continue
                seen.add(key)
                rec = {'key': key, 'name': r['name'], 'phone': r['phone'],
                       'addr': r['addr'], 'cat': r['cat'], 'url': r['url'],
                       'source': f'{TAG}·{mall}'}
                fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
                added += 1
            n_new += added
            done_urls.add(u)
            st['done_urls'] = list(done_urls)
            save_state(st)
            log(f'[x] {mall} {u.rsplit("/", 2)[-2]} x {len(rows)} '
                f'xphone {sum(1 for r in rows if r["phone"])} xx {added} xx {n_new}')
            fh.flush()
            time.sleep(args.sleep + random.uniform(0, 1))
    except Exception as e:
        log(f'[xx] {type(e).__name__}: {str(e)[:200]} (xxxx, xxxxx)')
        import traceback
        traceback.print_exc()
        rc = 1
    finally:
        fh.close()
        with open(log_path, 'a', encoding='utf-8') as f:
            f.write('\n'.join(buf) + '\n')
    log(f'[xx] xxx {len(todo)} x, xx {n_new} x -> {JSONL}')
    return rc


if __name__ == '__main__':
    sys.exit(main())
