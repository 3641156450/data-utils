#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kompass DataDome 守护循环: 采集失败 → 自动换意大利节点 → 冷却 → 重试。

用法:
  python kompass_supervisor.py --attempts 40 --pages-per-run 150 --cooldown 180

机制:
  1. 从 mihomo API (127.0.0.1:9090, Bearer <MIHOMO_TOKEN>) 枚举含「意大利/Italy/ITA」的节点,
     逐个轮换切到 PROXY 组
  2. 每次调用 harvest_kompass.py --max-pages N --sleep 8
  3. 退出码 0 且队列采尽 → 收工退出(0); 退出码非 0(被拦) → 换下一节点, 冷却后重试
  4. 连续 attempts 次仍没采完 → 退出(1), 断点保留明天续
退出码: 0=队列采尽 | 1=重试次数用尽 | 2=mihomo API 不可用
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.request

API = 'http://127.0.0.1:9090'
HDR = {'Authorization': 'Bearer <MIHOMO_TOKEN>'}
BASE = r'<HK_TOOLKIT_DIR>'
STATE = BASE + r'\state_kompass.json'


def api(path, method='GET', body=None):
    req = urllib.request.Request(API + path, headers=HDR, method=method,
                                 data=json.dumps(body).encode() if body else None)
    with urllib.request.urlopen(req, timeout=10) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


def italy_nodes():
    d = api('/proxies/PROXY')
    return [n for n in d.get('all', [])
            if any(k in n for k in ('意大利', 'Italy', 'ITA', 'italy'))]


def switch(name):
    try:
        api('/proxies/PROXY', method='PUT', body={'name': name})
        return True
    except Exception:
        return False


def queue_total():
    """队列总页数(活动页文件行数)"""
    try:
        with open(BASE + r'\kompass_sm_activity.txt', encoding='utf-8') as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def done_pages():
    try:
        with open(STATE, encoding='utf-8') as f:
            return len(json.load(f).get('done', []))
    except Exception:
        return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--attempts', type=int, default=40)
    ap.add_argument('--pages-per-run', type=int, default=150)
    ap.add_argument('--cooldown', type=int, default=180, help='被拦后冷却秒数')
    ap.add_argument('--sleep', type=float, default=8.0, help='页间延时')
    args = ap.parse_args()

    try:
        nodes = italy_nodes()
    except Exception as e:
        print(f'[致命] mihomo API 不可用: {e}, 先启动 mihomo', flush=True)
        return 2
    if not nodes:
        print('[致命] 节点池里没有意大利节点', flush=True)
        return 2
    total = queue_total()
    print(f'[启动] 意大利节点 {len(nodes)} 个 | 队列 {total} 页 | 已采 {done_pages()} 页', flush=True)

    for i in range(1, args.attempts + 1):
        node = nodes[(i - 1) % len(nodes)]
        if not switch(node):
            print(f'[警告] 切节点失败, 沿用当前节点', flush=True)
        print(f'[{i}/{args.attempts}] 节点: {node}', flush=True)
        time.sleep(8)
        rc = subprocess.call([sys.executable, BASE + r'\harvest_kompass.py',
                              '--max-pages', str(args.pages_per_run),
                              '--sleep', str(args.sleep)], cwd=BASE)
        d = done_pages()
        print(f'[结果] 退出码 {rc} | 已采 {d}/{total} 页', flush=True)
        if d >= total:
            print('[收工] 队列采尽', flush=True)
            return 0
        if i < args.attempts:
            print(f'[冷却] {args.cooldown}s', flush=True)
            time.sleep(args.cooldown)
    print(f'[收场] {args.attempts} 次重试用尽, 已采 {done_pages()}/{total} 页(断点保留)', flush=True)
    return 1


if __name__ == '__main__':
    sys.exit(main())
