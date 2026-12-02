# -*- coding: utf-8 -*-
"""2026-11-29 治病脚本: 释放被 OTV seen_keys 错误卡住的合法净新增记录。

背景: data/state_ingest.json 的 OTV 断点累积了 78077 个 key, 其中约 3 万条
电话相对当前备用池全新、且能通过 ban_rules + R3 质量, 却因 key 已在 seen
被 screen_records 直接跳过, 永远无法入库 (历史误标记遗留)。

本脚本: 对 OTV seen 中每个 key, 若其电话尾8位不在当前池、且过 ban_rules/R3,
则从 OTV seen 移除(释放回炉)。不改任何 jsonl 底账、不改主表、不改 D 盘库。
释放后交给 daily_grow_backup.py 的正常 screen_records + multi_round_review 管道
筛入并终审, 保证口径一致。

用法: python release_otv_stuck_20261129.py [--dry-run]
"""
import argparse
import csv
import importlib.util
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
STATE = os.path.join(DATA, 'state_ingest.json')
POOL_CSV = os.path.join(DATA, 'hk_contacts_backup.csv')
OTV_JSONL = os.path.join(DATA, 'overture_records.jsonl')


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def phone8(s):
    return re.sub(r'\D', '', s or '')[-8:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    dgb = load_module('dgb', os.path.join(BASE, 'daily_grow_backup.py'))
    br = load_module('ban_rules_mod', os.path.join(BASE, 'ban_rules.py'))

    pool_ph = set()
    with open(POOL_CSV, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            pool_ph.add(phone8(r.get('電話', '')))

    st = json.load(open(STATE, encoding='utf-8'))
    otv_seen = set(st.get('OTV', []))
    r3junk = re.compile(r'(https?://|www\.|\.com|\.hk\b)', re.I)

    # OTV key -> (telephone-free, legal) 判定
    release = set()
    stat = {'total_seen': len(otv_seen), 'in_pool': 0, 'mine': 0, 'bad': 0, 'release': 0}
    for line in open(OTV_JSONL, encoding='utf-8'):
        try:
            rec = json.loads(line)
        except Exception:
            continue
        key = rec.get('key') or ''
        if key not in otv_seen:
            continue
        try:
            row = dgb.normalize_otv(rec)
        except Exception:
            row = None
        if not row:
            stat['bad'] += 1
            continue
        d8 = phone8(row['电话']) if '电话' in row else phone8(row['電話'])
        if d8 in pool_ph:
            stat['in_pool'] += 1
            continue
        nm = row['公司名稱']
        if br.is_mine(nm, row['郵箱'], row['來源鏈接'], row['類別']):
            stat['mine'] += 1
            continue
        if (len(nm) < 2 or re.search(r'\d{8}', nm) or r3junk.search(nm)
                or not dgb.PHONE_RE.match(row['電話'])):
            stat['bad'] += 1
            continue
        release.add(key)

    stat['release'] = len(release)
    print('[核算]', stat)

    if a.dry_run:
        print('[dry-run] 未改动 state')
        return 0

    new_seen = [k for k in st['OTV'] if k not in release]
    st['OTV'] = new_seen
    tmp = STATE + '.tmp_20261129'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, STATE)
    print(f'[释放] OTV seen {len(otv_seen)} -> {len(new_seen)} (释放 {len(release)} 条回炉)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
