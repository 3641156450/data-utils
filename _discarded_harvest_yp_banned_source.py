#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""YP 香港黄页采集器(直连零反爬, 源7)。

入口:
  https://www.yp.com.hk/Category/{大类}/zh  →  子分类(/Category/{大类}/{中类}/{子类}/p1/zh)
  → 分页列表(p1..pN) → 列表页直接带 tel:NNNNNNNN + 公司名(每页 20 条, 无需进详情页)

用法:
  python harvest_yp.py --max-pages 0        # 采到队列走完
  python harvest_yp.py --max-pages 200      # 本次最多翻 200 个列表页
  python harvest_yp.py --rediscover         # 重建子分类队列(大类页变更时)

退出码: 0=成功 | 1=内部异常 | 2=连续多页失败(疑似被拦, 断点已存可重跑)
记录格式(jsonl): {'key','name','phone','email','url','cat'}
  key = 列表页URL#tel#name(同一商户同页只记一次)
"""
import argparse
import json
import os
import random
import re
import sys
import time
import traceback

from curl_cffi import requests as cr

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
JSONL = os.path.join(DATA, 'yp_records.jsonl')
STATE = os.path.join(DATA, 'state_yp.json')
HOST = 'https://www.yp.com.hk'
SLEEP = 1.0
RETRY = 4
BAN_STREAK = 15

# 12 个大类(首页导航)
TOP_CATS = [
    'Business-Professional-Services', 'Printing-Office-Equipment',
    'Transportation-Logistics', 'Construction-Decoration-Environmental-Engineering',
    'Household-Products-Services-Pets', 'Food-Products-Restaurant-Equipment',
    'Metals-Machinery-Equipment', 'Electronics-Equipment',
    'Plastics-Petro-Chemicals-Chemicals', 'Medical-Beauty-Health-Care-Services',
    'Dining-Entertainment-Shopping-Travel', 'Computer-Information-Technology',
]
RE_SUB = re.compile(r'href="(/Category/[A-Za-z][^"]+/p1/zh)"')
RE_TEL = re.compile(
    r'href="tel:(\d{8})"[^>]*?GoogleAnalytic_ListAction\(\'tel\',\s*\'([^\']+)\'')
RE_TEL_PLAIN = re.compile(r'href="tel:(\d{8})"')

sys.path.insert(0, BASE)
from harvest_opendi import map_cats  # 英文分类 → 中文禁行业词, 对齐 ban_rules


def fetch(url):
    """GET 带重试退避; 返回 (status, html|None)"""
    for k in range(RETRY):
        try:
            r = cr.get(url, impersonate='safari184', timeout=25,
                       headers={'Accept-Language': 'zh-HK,zh;q=0.9,en;q=0.8'})
            if r.status_code == 200:
                return 200, r.text
            time.sleep(2 ** k + random.random())
        except Exception:
            time.sleep(2 ** k + random.random())
    return None, None


def load_state():
    if os.path.exists(STATE):
        try:
            with open(STATE, encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {'queue': [], 'done': []}


def save_state(st):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, STATE)


def discover():
    """从 12 个大类页抓全部子分类 URL(p1/zh); 零结果自动重试一次(防空壳变体页)"""
    queue = []
    for c in TOP_CATS:
        subs = []
        for attempt in (1, 2):
            code, html = fetch(f'{HOST}/Category/{c}/zh')
            if code != 200:
                continue
            subs = list(dict.fromkeys(RE_SUB.findall(html)))
            if subs:
                break
            time.sleep(3)
        if not subs:
            print(f'[发现] 大类 {c} 两轮均 0 子分类, 跳过(可 --rediscover 重试)')
            continue
        queue.extend(f'{HOST}{s}' for s in subs)
        print(f'[发现] {c}: {len(subs)} 子分类 (累计 {len(queue)})')
        time.sleep(SLEEP)
    return queue


def parse_list(html, page_url):
    """列表页 → 记录列表; 电话+公司名成对提取"""
    recs, seen = [], set()
    for tel, name in RE_TEL.findall(html):
        name = name.strip()
        if not name or tel in seen:
            continue
        seen.add(tel)
        recs.append({'key': f'{page_url}#{tel}#{name[:40]}',
                     'name': name, 'phone': f'+852 {tel[:4]} {tel[4:]}',
                     'email': '', 'url': page_url,
                     'cat': ''})
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--max-pages', type=int, default=0,
                    help='本次最多翻的列表页数; 0=采到队列走完')
    ap.add_argument('--sleep', type=float, default=SLEEP)
    ap.add_argument('--rediscover', action='store_true',
                    help='重建子分类队列(忽略已存队列)')
    args = ap.parse_args()

    st = load_state()
    if args.rediscover or not st.get('queue'):
        print('[发现] 抓取子分类队列...')
        st['queue'] = discover()
        st['done'] = []
        save_state(st)
    print(f'[队列] {len(st["queue"])} 子分类, 已完成 {len(st["done"])}')

    pages = 0       # 本次翻页数
    total_new = 0
    fail_streak = 0
    out = open(JSONL, 'a', encoding='utf-8')

    for cat_url in st['queue']:
        if cat_url in st['done']:
            continue
        pno = 1
        while True:
            if args.max_pages and pages >= args.max_pages:
                break
            url = re.sub(r'/p\d+/zh$', f'/p{pno}/zh', cat_url)
            code, html = fetch(url)
            if code != 200 or not html:
                fail_streak += 1
                if fail_streak >= BAN_STREAK:
                    print(f'[阻断] 连续 {fail_streak} 页失败, 断点已存, 退出码 2')
                    out.close(); save_state(st); sys.exit(2)
                break
            fail_streak = 0
            pages += 1
            recs = parse_list(html, url)
            n_new = 0
            for r in recs:
                out.write(json.dumps(r, ensure_ascii=False) + '\n')
                n_new += 1
            total_new += n_new
            out.flush()
            if pno % 5 == 0 or (pno == 1 and len(st['queue']) <= 3):
                print(f'[采] p{pno} {url.split("/Category/")[1][:50]}: +{n_new} (本次累计 {total_new})')
            # 采尽判定: 空页收尾; 但同页号返回数据却零新增也计数(翻页超界回显第一页的坑)
            if not recs:
                break
            if pno >= 200:
                break
            pno += 1
            time.sleep(args.sleep + random.random() * 0.5)
        st['done'].append(cat_url)
        if args.max_pages and pages >= args.max_pages:
            print(f'[限额] 本次翻页达 {args.max_pages}, 断点已存')
            break

    out.close()
    save_state(st)
    print(f'[汇总] 本次翻页 {pages}, 新记录 {total_new}, 队列完成 {len(st["done"])}/{len(st["queue"])}')
    sys.exit(0)


if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        sys.exit(1)
