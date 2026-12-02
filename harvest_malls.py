# -*- coding: utf-8 -*-
"""商场店铺目录采集器 (2026-11-25 新矿: Harbour City 海港城等)。
服务端渲染的 mall 目录页, 每行 = 店铺名 + 铺位 + 电话 + 分类 + 详情链接。

适配表: MALLS = { mall: {'parser': ..., 'list_urls': [...]}}
新商场只加配置/解析函数, 不动主流程。

用法:
  python harvest_malls.py                    # 全部商场续采
  python harvest_malls.py --only harbourcity # 只采指定商场
  python harvest_malls.py --max-urls 3       # 限页测试
  python harvest_malls.py --proxy http://127.0.0.1:7890  # 走代理(默认直连)
输出: data/mall_records.jsonl (断点 state_malls.json; 已有 key 自动跳过)
日志: logs/mall_YYYY-MM-DD.log
退出码: 0=正常收工 | 1=内部异常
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
TAG = 'HK商场店铺目录'


# ---------------- 解析器 ----------------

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
    """海港城: <a class="listing__row..." href> 内 name/zone/phone/cat 单元格"""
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


# ---------------- 适配表 ----------------

def _ajax_json(base, action, params, timeout=30):
    """POST WP admin-ajax 拿 JSON (urllib, 无新依赖)"""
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
    """新城市广场: AngularJS 壳, 店铺数据走 WP AJAX action=get_shops
    type 实参是 shoppings / dinings (init('shoppings'))"""
    out = []
    for t in ('shoppings', 'dinings'):
        try:
            d = _ajax_json('https://www.newtownplaza.com.hk', 'get_shops', {'type': t})
        except Exception as e:
            print(f'[newtownplaza] AJAX {t} 失败: {type(e).__name__}: {str(e)[:120]}')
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
            # key 用详情页 slug / 铺位号, 不用 primary_slug(那是分类, 会撞)
            slug = ''
            if s.get('url'):
                slug = str(s['url']).rstrip('/').split('/')[-1]
            key = slug or str(s.get('shop_number') or '').strip() or f'{name}:{p}'
            out.append({'key': f'{t}:{key}', 'name': name, 'phone': p,
                        'addr': addr, 'cat': cat, 'url': s.get('url') or url})
    return out

def parse_tsuenwanplaza(html, url):
    """荃湾广场: WordPress 卡片, content-for-mobile 块内 h5 名称/铺位/电话"""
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
        slug = re.search(r'href="(https://www\.tsuenwanplaza\.com\.hk/shop/[^"]+|[^"]*/shop/[^"]+)"', seg)
        key = slug.group(1).rstrip('/').split('/')[-1] if slug else f'{_txt(name.group(1))}:{p}'
        out.append({'key': key, 'name': _txt(name.group(1)),
                    'phone': p,
                    'addr': _txt(loc.group(1)) if loc else '',
                    'cat': cat.group(1) if cat else '', 'url': url})
    return out


def _json_str(s):
    """JSON 字符串值解码: unicode 转义 + HTML 实体"""
    import html as _html
    if '\\u' in s:
        s = s.encode().decode('unicode_escape')
    return _html.unescape(s).strip()


def parse_eastpointcity(html, url):
    """东港城: 页面内嵌 JSON, shop_telephone/shop_name_tc/shop_no 字段"""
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
    """太古城中心: tenant-tile 卡片, data-shop_name + tel: 链接。
    以 tile 起点切片到下一个 tile 起点, 窗口内找 tel/slug/铺位。"""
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
        loc = re.search(r'href="/zh-hk/shop/([^"#]+)#?[^"]*"[^>]*>.*?<span>([^<]*)</span>',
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
                    'url': (f'https://www.cityplaza.com/zh-hk/shop/{slug.group(1)}/'
                            if slug else url)})
    return out


MALLS = {
    'harbourcity': {
        'parser': parse_harbourcity,
        'list_urls': [
            'https://www.harbourcity.com.hk/tc/shop-dine/shop/',
            'https://www.harbourcity.com.hk/tc/shop-dine/restaurant/',
        ],
    },
    'tsuenwanplaza': {
        'parser': parse_tsuenwanplaza,
        'list_urls': [
            'https://www.tsuenwanplaza.com.hk/shopping/',
            'https://www.tsuenwanplaza.com.hk/dining/',
        ],
    },
    'eastpointcity': {
        'parser': parse_eastpointcity,
        'list_urls': ['https://www.eastpointcity.com.hk/shopping-2/'],
    },
    'newtownplaza': {
        'parser': parse_newtownplaza,
        'list_urls': ['https://www.newtownplaza.com.hk/tc/shopping/'],
    },
    'cityplaza': {
        'parser': parse_cityplaza,
        'list_urls': [
            'https://www.cityplaza.com/zh-hk/shop?key=level&q=cityplaza',
            'https://www.cityplaza.com/zh-hk/dine?key=level&q=cityplaza',
        ],
    },
}


# ---------------- 通用设施 ----------------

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
        'User-Agent': UA, 'Accept-Language': 'zh-HK,zh;q=0.9,en;q=0.8',
        'Accept': 'text/html,application/xhtml+xml'})
    last = None
    for i in range(3):  # 3 次重试, 退避 2/4/8s
        try:
            with opener.open(req, timeout=timeout) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:
            last = e
            time.sleep(2 ** (i + 1))
    raise last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='', help='逗号分隔只采指定商场')
    ap.add_argument('--max-urls', type=int, default=0, help='本次最多采多少列表页; 0=全部')
    ap.add_argument('--proxy', default='', help='代理; 空=直连')
    ap.add_argument('--sleep', type=float, default=2.0, help='页间延时(秒)')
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
    log(f'[断点] 已采列表页 {len(done_urls)} | 已有记录 {len(seen)}')

    targets = {k: v for k, v in MALLS.items()
               if not args.only or k in args.only.split(',')}
    todo = [(mall, u) for mall, cfg in targets.items()
            for u in cfg['list_urls'] if u not in done_urls]
    log(f'[队列] 待采 {len(todo)} 页 (商场 {len(targets)} 个)')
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
            log(f'[页] {mall} {u.rsplit("/", 2)[-2]} 行 {len(rows)} '
                f'带电话 {sum(1 for r in rows if r["phone"])} 新增 {added} 累计 {n_new}')
            fh.flush()
            time.sleep(args.sleep + random.uniform(0, 1))
    except Exception as e:
        log(f'[异常] {type(e).__name__}: {str(e)[:200]} (断点已存, 可重跑续采)')
        import traceback
        traceback.print_exc()
        rc = 1
    finally:
        fh.close()
        with open(log_path, 'a', encoding='utf-8') as f:
            f.write('\n'.join(buf) + '\n')
    log(f'[汇总] 本次采 {len(todo)} 页, 新增 {n_new} 条 -> {JSONL}')
    return rc


if __name__ == '__main__':
    sys.exit(main())
