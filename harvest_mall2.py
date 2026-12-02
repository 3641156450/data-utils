# -*- coding: utf-8 -*-
"""harvest_mall2.py — 2026-12-02 新商场源采集器(接 thelane 等未采商场)。

数据源: 香港商场官网店铺目录, 一页 JSON 内嵌全部店名+电话, 直连可用, 无反爬。
已接入站点(SITES):
  thelane  - data-bs-pins='[{tel,text,location.text},...]'  (连理街)
后续新商场按 parse_xxx 函数扩展即可, 无需改主流程。

输出: data/mall2_records.jsonl  (字段与 mall_records.jsonl 兼容: key/name/phone/addr/cat/url/source)
断点: state_mall2.json  {done: [site]}, 每个站点只采一次(静态目录, 变更慢, 每月可 --force 重采)
幂等: 按 key 去重, 原子追加, 重跑不产生重复行。

用法:
  python harvest_mall2.py               # 增量: 只采未done的站点
  python harvest_mall2.py --force       # 强制重采全部站点(每月一次刷新增减店铺)
  python harvest_mall2.py --site thelane --force   # 只重采某站
退出码: 0=成功(含0新增) | 1=全部失败 | 2=部分站点失败
"""
import argparse
import json
import os
import re
import sys
import urllib3
from curl_cffi import requests as creq
urllib3.disable_warnings()

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
# 并入现有商场记录文件: daily_grow_backup.py 的 mall_recs()/mall_screen() 零改动即可吃到新源
OUT = os.path.join(DATA, 'mall_records.jsonl')
STATE = os.path.join(BASE, 'state_mall2.json')

SITES = {
    'thelane': 'https://www.thelane.com.hk/tch/shops',
}
# 后续扩展示例(解析函数写好即可解开注释):
# 'pacificplace': 'https://www.pacificplace.com.hk/en/directory',

PHONE_OK = re.compile(r'^[23569]\d{7}$')


def clean_phone(s):
    d = re.sub(r'\D', '', str(s or ''))
    return d if len(d) == 8 and d[0] in '23569' and not re.match(r'^(19|20)\d{6}$', d) else ''


def parse_thelane(html, url):
    """连理街: data-bs-pins='[{tel, text(店名), location.text(铺位)},...]'"""
    m = re.search(r"data-bs-pins='(\[.*?\])'", html, re.S)
    if not m:
        return []
    raw = m.group(1).replace('&quot;', '"').replace('&#39;', "'")
    try:
        arr = json.loads(raw)
    except Exception:
        return []
    out = []
    for o in arr:
        if not isinstance(o, dict):
            continue
        name = (o.get('text') or '').strip()
        tel = clean_phone(o.get('tel'))
        loc = ((o.get('location') or {}).get('text') or '').strip() if isinstance(o.get('location'), dict) else ''
        if not name or not tel:
            continue
        out.append({
            'key': f'thelane:{tel}:{re.sub(chr(32), "", name)}',
            'name': name, 'phone': tel, 'addr': loc,
            'cat': '', 'url': url, 'source': 'HK商场店铺目录·thelane',
        })
    return out


PARSERS = {'thelane': parse_thelane}


def load_state():
    if os.path.exists(STATE):
        try:
            return json.load(open(STATE, encoding='utf-8'))
        except Exception:
            pass
    return {'done': []}


def save_state(st):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE)


def existing_keys():
    keys = set()
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as f:
            for line in f:
                try:
                    keys.add(json.loads(line)['key'])
                except Exception:
                    pass
    return keys


def fetch(url):
    for i in range(3):
        try:
            r = creq.get(url, timeout=30, impersonate='chrome', verify=False)
            if r.status_code == 200:
                return r.text
        except Exception:
            pass
        if i < 2:
            import time
            time.sleep(2 + i * 3)
    return None


def main():
    ap = argparse.ArgumentParser(description='新商场源采集器(thelane 等)')
    ap.add_argument('--force', action='store_true', help='强制重采全部站点')
    ap.add_argument('--site', default='', help='只采指定站点')
    args = ap.parse_args()

    st = load_state()
    done = set(st.get('done', []))
    have = existing_keys()
    targets = [s for s in SITES if (not args.site or s == args.site)
               and (args.force or s not in done)]
    if not targets:
        print('[跳过] 无待采站点(全部已done, 需要 --force 重采)', flush=True)
        return 0

    new_rows, failed = [], []
    for site in targets:
        url = SITES[site]
        html = fetch(url)
        if html is None:
            failed.append(site)
            print(f'[{site}] 抓取失败', flush=True)
            continue
        parser = PARSERS.get(site)
        rows = parser(html, url) if parser else []
        fresh = [r for r in rows if r['key'] not in have]
        for r in fresh:
            have.add(r['key'])
        new_rows.extend(fresh)
        done.add(site)
        print(f'[{site}] 解析 {len(rows)} 条, 新增 {len(fresh)} 条', flush=True)

    if new_rows:
        if os.path.exists(OUT):
            _append_atomic(new_rows)
        else:
            tmp = OUT + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                for r in new_rows:
                    f.write(json.dumps(r, ensure_ascii=False) + '\n')
            os.replace(tmp, OUT)
    st['done'] = sorted(done)
    save_state(st)
    print(f'[完成] 新增 {len(new_rows)} 条 -> {OUT}; 失败站点 {failed}', flush=True)
    return 2 if failed and new_rows else (1 if failed else 0)


def _append_atomic(rows):
    """已有文件时: 追加写临时副本再原子替换, 避免中断留半行。"""
    tmp = OUT + '.tmp'
    with open(OUT, encoding='utf-8') as src, open(tmp, 'w', encoding='utf-8') as dst:
        for line in src:
            dst.write(line)
        for r in rows:
            dst.write(json.dumps(r, ensure_ascii=False) + '\n')
    os.replace(tmp, OUT)


if __name__ == '__main__':
    sys.exit(main())
