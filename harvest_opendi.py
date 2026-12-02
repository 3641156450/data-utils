#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Opendi 香港 B2B 目录采集器(直连零反爬, 源6)。

入口:
  https://www.opendi.hk/hong-kong/  →  A-Z 字母索引 → 分类页(/hong-kong/{L}/{id}.html)
  → 分页列表({id}_{n}.html) → 公司详情页(/hong-kong/{id}.html)
  详情页 JSON-LD LocalBusiness 自带 name/telephone/address, 直连可采。

用法:
  python harvest_opendi.py --max-pages 300      # 本次最多采 300 个详情页
  python harvest_opendi.py --max-pages 0        # 采到队列走完
  python harvest_opendi.py --max-lists 600      # 本次最多翻 600 个列表页(发现阶段)

退出码: 0=成功 | 1=内部异常 | 2=连续多页失败(疑似被拦, 断点已存可重跑)
记录格式(jsonl): {'key','name','phone','email','url','cat'}
  key = 详情页 URL, 与 daily_grow 的 jsonl_recs() 消费端对齐
"""
import argparse
import json
import os
import random
import re
import sys
import time
import traceback
from string import ascii_uppercase

from curl_cffi import requests as cr

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
JSONL = os.path.join(DATA, 'opendi_records.jsonl')
STATE = os.path.join(DATA, 'state_opendi.json')
HOST = 'https://www.opendi.hk'
UA_LANG = 'zh-HK,zh;q=0.9,en;q=0.8'
SLEEP = 1.2              # 页间基础延时(秒)
RETRY = 4
BAN_STREAK = 15          # 连续 N 次失败 → 判定被拦
# 2026-11-28: 本机 UDP/53 间歇性超时(路由器 DNS 故障), 系统解析 www.opendi.hk 失败。
# curl_cffi 底层 libcurl 支持 doh_url, 走 DoH(HTTPS) 绕过系统 DNS。默认关闭,
# 由环境变量 OPENDI_DOH 注入(如 https://doh.pub/dns-query), 不影响正常网络下的原行为。
# 默认走 doh.pub(腾讯公共 DoH), 正常网络下亦稳定; 可用 OPENDI_DOH= 显式清空关闭。
DOH_URL = os.environ.get('OPENDI_DOH', 'https://doh.pub/dns-query').strip()

RE_LOCALBIZ = re.compile(r'"@type":"LocalBusiness"')
RE_DETAIL = re.compile(r'href="(https://www\.opendi\.hk/hong-kong/(\d+)\.html)"')
RE_PAGE2 = re.compile(r'href="(https://www\.opendi\.hk/hong-kong/(\d+_\d+)\.html)"')
RE_CAT_URL = re.compile(r'href="(https://www\.opendi\.hk/hong-kong/([A-Z])/(\d+)\.html)"')
RE_MAILTO = re.compile(r'href="mailto:([^"@]+@[^"@]+\.[a-zA-Z]{2,})"')
RE_CATS = re.compile(r'<h3>Categories</h3>\s*(.*?)</', re.S)

# Opendi 英文分类 → 中文分类词(对齐 ban_rules CAT_BAN 的中文词表, 让禁行业雷规则自然命中)
EN_CAT_MAP = {
    'dentists': '医疗', 'dental': '医疗', 'doctor': '医疗', 'doctors': '医疗',
    'medical': '医疗', 'hospital': '医疗', 'hospitals': '医疗', 'clinic': '医疗',
    'clinics': '医疗', 'pharmacy': '医疗', 'pharmacies': '医疗', 'health': '医疗',
    'veterinary': '医疗', 'physiotherapy': '医疗', 'nursing': '医疗', 'midwives': '医疗',
    'lawyers': '法律', 'law': '法律', 'legal': '法律', 'solicitors': '法律',
    'barristers': '法律', 'attorneys': '法律', 'advocates': '法律',
    'notaries': '法律', 'patent': '法律',
    'schools': '教育', 'school': '教育', 'kindergarten': '教育', 'kindergartens': '教育',
    'nursery': '教育', 'colleges': '教育', 'college': '教育', 'university': '教育',
    'universities': '教育', 'education': '教育', 'tutoring': '教育', 'tutors': '教育',
    'training': '教育', 'tuition': '教育', 'language': '教育', 'institutes': '教育',
    'churches': '宗教', 'church': '宗教', 'temple': '宗教', 'temples': '宗教',
    'mosque': '宗教', 'religious': '宗教', 'religion': '宗教', 'monastery': '宗教',
    'banks': '金融', 'bank': '金融', 'banking': '金融', 'insurance': '金融',
    'finance': '金融', 'financial': '金融', 'loans': '金融', 'loan': '金融',
    'mortgages': '金融', 'pawnbrokers': '金融', 'pawn': '金融', 'money': '金融',
    'exchange': '金融', 'forex': '金融', 'investment': '金融', 'securities': '金融',
    'associations': '協會', 'association': '協會', 'chambers': '協會',
    'federation': '協會', 'federations': '協會', 'councils': '協會',
    'charities': '協會', 'charity': '協會', 'clubs': '協會', 'societies': '協會',
    'government': '政府机构', 'governmental': '政府机构', 'consulates': '政府机构',
    'consulate': '政府机构', 'embassies': '政府机构', 'embassy': '政府机构',
    'parking': '停车场', 'car park': '停车场',
    'secretarial': '秘书公司', 'company registration': '秘书公司',
    'corporate services': '秘书公司',
}


def map_cats(raw):
    """原始分类串('Dentists, Medical Centres') → 中文分类; 命中禁行业词优先返回"""
    words = [w.strip().lower() for w in raw.replace('/', ',').split(',') if w.strip()]
    banned = [EN_CAT_MAP[w] for w in words if w in EN_CAT_MAP]
    if banned:
        return banned[0]   # 任一分类词命中禁行业 → 整条归入该类, 让 CAT_BAN 拦截
    return words[0][:30] if words else '商贸服务'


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
    return ''   # 脏号(如 +85285225734219 带尾巴)直接丢弃


def fetch(url):
    """带重试抓取; 返回 (status, text) | (None, err)"""
    extra = {'doh_url': DOH_URL} if DOH_URL else {}
    for attempt in range(RETRY):
        try:
            r = cr.get(url, impersonate='safari184', timeout=30, **extra,
                       headers={'accept-language': UA_LANG,
                                'accept': 'text/html,application/xhtml+xml,*/*;q=0.8'})
            return r.status_code, r.text
        except Exception as e:
            wait = 15 * (attempt + 1)
            print(f'  [重试 {attempt + 1}/{RETRY}] {type(e).__name__}: {str(e)[:60]}, {wait}s', flush=True)
            time.sleep(wait)
    return None, 'retry-exhausted'


def log(msg):
    print(f'[{time.strftime("%H:%M:%S")}] {msg}', flush=True)


def parse_detail(html, url):
    """详情页 → 记录(或 None)。LD 块是 JSON 数组, 整块 loads 后遍历"""
    for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        if not RE_LOCALBIZ.search(x):
            continue
        try:
            data = json.loads(x)
        except Exception:
            continue
        items = data if isinstance(data, list) else [data]
        for d in items:
            if not isinstance(d, dict) or d.get('@type') != 'LocalBusiness':
                continue
            name = str(d.get('name', '')).strip()
            tel = d.get('telephone') or ''
            if not name or not tel:
                continue
            phone = std_phone(tel)
            if not phone:
                continue
            email = ''
            m = RE_MAILTO.search(html)
            if m:
                email = m.group(1).strip().lower()
            cm = RE_CATS.search(html)
            cat = ''
            if cm:
                cat = map_cats(re.sub(r'<[^>]+>', '', cm.group(1)).strip())
            addr = ''
            a = d.get('address')
            if isinstance(a, dict):
                addr = str(a.get('streetAddress', '')).strip()[:80]
            return {'key': url, 'name': name, 'phone': phone, 'email': email,
                    'url': url, 'cat': cat or (addr.split(',')[0][:30] if addr else '商贸服务')}
    return None


def discover(st, max_lists):
    """发现阶段: A-Z 字母索引 → 分类页 → 列表分页, 收集详情 URL 进队列"""
    if max_lists <= 0:
        return 0   # 纯采集模式: 不做发现(队列靠既有断点/全量扫描补)
    queue = st.get('queue', [])
    qlen = len(queue)
    lists_done = set(st.get('list_done', []))
    letters_done = set(st.get('letters_done', []))
    n_list = 0
    for L in ascii_uppercase:
        if f'letter:{L}' in letters_done:
            continue
        url = f'{HOST}/hong-kong/{L}/'
        code, html = fetch(url)
        letters_done.add(f'letter:{L}')
        if code != 200 or not html:
            log(f'[发现] 字母 {L} HTTP {code}(跳过, 重跑不再浪费)')
            continue
        cats = RE_CAT_URL.findall(html)
        log(f'[发现] 字母 {L}: {len(set(c[0] for c in cats))} 分类')
        for cat_url, _, _ in set(cats):
            st['queue'] = list(queue)[-300000:]
            st['letters_done'] = sorted(letters_done)[-200:]
            st['list_done'] = sorted(lists_done)[-100000:]
            save_state(st)
            # 逐分类翻列表页
            to_fetch = [cat_url]
            while to_fetch and n_list < max_lists:
                lp = to_fetch.pop(0)
                if lp in lists_done:
                    continue
                code2, html2 = fetch(lp)
                n_list += 1
                time.sleep(SLEEP + random.uniform(0, 0.8))
                if code2 != 200 or not html2:
                    log(f'[发现] 列表页 HTTP {code2}: {lp[-40:]}')
                    continue
                lists_done.add(lp)
                details = RE_DETAIL.findall(html2)
                for du, did in details:
                    if du not in queue:
                        queue.append(du)
                pages2 = RE_PAGE2.findall(html2)
                for pu, _ in pages2:
                    if pu not in lists_done and pu not in to_fetch:
                        to_fetch.append(pu)
                if len(queue) > qlen and len(queue) % 100 < len(details):
                    log(f'[发现] 队列 {len(queue)} (+{len(queue)-qlen}), 列表页 {n_list}/{max_lists}')
            st['queue'] = list(queue)[-300000:]
            st['list_done'] = sorted(lists_done)[-100000:]
            save_state(st)
        st['letters_done'] = sorted(letters_done)[-200:]
        st['queue'] = list(queue)[-300000:]
        st['list_done'] = sorted(lists_done)[-100000:]
        save_state(st)
        if n_list >= max_lists:
            break
    log(f'[发现] 本次翻 {n_list} 列表页, 队列 {len(queue)} 条详情待采')
    return n_list


def harvest_details(st, max_pages, sleep):
    """采集阶段: 队列详情页 → jsonl"""
    queue = st.get('queue', [])
    seen_run = set()
    n_new, pages_done, ban_streak = 0, 0, 0
    fh = open(JSONL, 'a', encoding='utf-8')
    try:
        idx = 0
        while idx < len(queue):
            if max_pages and pages_done >= max_pages:
                log(f'[限页] 达到 --max-pages={max_pages}')
                break
            url = queue[idx]
            idx += 1
            code, html = fetch(url)
            time.sleep(sleep + random.uniform(0, 0.8))
            if code != 200 or not html:
                ban_streak += 1
                log(f'[失败] HTTP {code}: {url[-40:]} (连败 {ban_streak}/{BAN_STREAK})')
                if ban_streak >= BAN_STREAK:
                    log('[被拦] 连续多页失败, 中止(断点已存, 重跑续采)')
                    return 2
                continue
            ban_streak = 0
            rec = parse_detail(html, url)
            # 成功与否都从队列移除(详情页无电话也无翻案价值)
            if rec and rec['key'] not in seen_run:
                seen_run.add(rec['key'])
                fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
                n_new += 1
            pages_done += 1
            st['queue'] = queue[idx:]
            save_state(st)
            if pages_done % 20 == 0:
                log(f'[详情 {pages_done}] {url.split("opendi.hk")[1][:45]} 新增 {n_new}')
        fh.flush()
    finally:
        fh.close()
    log(f'[汇总] 本次详情 {pages_done} 页, 新增 {n_new} 条, 队列剩 {len(queue) - idx}')
    return 0


def main():
    ap = argparse.ArgumentParser(description='Opendi 香港 B2B 目录采集')
    ap.add_argument('--max-pages', type=int, default=0,
                    help='本次最多采多少个详情页, 0=队列走完')
    ap.add_argument('--max-lists', type=int, default=300,
                    help='发现阶段最多翻多少列表页')
    ap.add_argument('--sleep', type=float, default=SLEEP)
    args = ap.parse_args()

    st = load_state()
    log(f'[断点] 队列 {len(st.get("queue", []))} | 列表已翻 {len(st.get("list_done", []))} | '
        f'字母 {len(st.get("letters_done", []))}/26')
    rc = 0
    try:
        discover(st, args.max_lists)
        rc = harvest_details(st, args.max_pages, args.sleep)
    except Exception as e:
        log(f'[异常] {type(e).__name__}: {str(e)[:200]} (断点已存, 可重跑续采)')
        traceback.print_exc()
        rc = 1
    return rc


if __name__ == '__main__':
    sys.exit(main())
