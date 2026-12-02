# -*- coding: utf-8 -*-
"""2026-11-29 xxxx: xxx OTV seen_keys xxxxxxxxxxxx。

xx: data/state_ingest.json x OTV xxxxx 78077 x key, xxx 3 xx
phonexxxxxxxxx、xxxx ban_rules + R3 xx, xx key xx seen
x screen_records xxxx, xxxxxx (xxxxxxx)。

xxx: x OTV seen xxx key, xxphonex8xxxxxx、xx ban_rules/R3,
xx OTV seen xx(xxxx)。xxxx jsonl xx、xxxx、xx D xx。
xxxxx daily_grow_backup.py xxx screen_records + multi_round_review xx
filterxxxx, xxxxxx。

xx: python release_otv_stuck_20261129.py [--dry-run]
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
POOL_CSV = os.path.join(DATA, 'rg_contacts_backup.csv')
OTV_JSONL = os.path.join(DATA, 'siteC_records.jsonl')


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
            pool_ph.add(phone8(r.get('phone', '')))

    st = json.load(open(STATE, encoding='utf-8'))
    otv_seen = set(st.get('OTV', []))
    r3junk = re.compile(r'(https?://|www\.|\.com|\.rg\b)', re.I)

#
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
        d8 = phone8(row['phone']) if 'phone' in row else phone8(row['phone'])
        if d8 in pool_ph:
            stat['in_pool'] += 1
            continue
        nm = row['companyxx']
        if br.is_mine(nm, row['email'], row['xsourcexx'], row['xx']):
            stat['mine'] += 1
            continue
        if (len(nm) < 2 or re.search(r'\d{8}', nm) or r3junk.search(nm)
                or not dgb.PHONE_RE.match(row['phone'])):
            stat['bad'] += 1
            continue
        release.add(key)

    stat['release'] = len(release)
    print('[xx]', stat)

    if a.dry_run:
        print('[dry-run] xxx state')
        return 0

    new_seen = [k for k in st['OTV'] if k not in release]
    st['OTV'] = new_seen
    tmp = STATE + '.tmp_20261129'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, STATE)
    print(f'[xx] OTV seen {len(otv_seen)} -> {len(new_seen)} (xx {len(release)} xxx)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
