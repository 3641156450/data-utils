# -*- coding: utf-8 -*-
r"""xxxxxxx：xxxxxxxx，xxxxxxx。"""
import csv
import os
import sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))
DATA = os.path.join(BASE, 'data')

from _human2_bad_names import norm
from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history
from apply_human_review4_20261202 import load_removed_names
from apply_final_read_20261202 import (
    all_hit, soft_cat_ok, PRO_BLOCK, NON_IND, BLOCK_NAME, load_final_mines,
)
from rescreen_delivery_20261202 import company_key
from suppression_filter import build_suppression, phone8

EXT_CAT = {'mfg', 'mfgxx', 'xx', 'xxxx', 'xxxx',
           'xxxx', 'xxxx', 'xxxx', 'xxxx', 'xxxx',
           'xxxx', 'xxxx', 'xxxx', 'xxxx', 'xxxx'}

POOL = os.path.join(DATA, 'rg_contacts_backup.csv')
ALT = [
    os.path.join(OUT, 'xxxx_newsource_20261202.csv'),
    os.path.join(OUT, 'xxxx_10000_20261202.csv'),
]
CUR = os.path.join(OUT, '20261202_10000.csv')


def audit(pool_path, label):
    rows = list(csv.DictReader(open(pool_path, encoding='utf-8-sig')))
    cur = list(csv.DictReader(open(CUR, encoding='utf-8-sig')))
    seen_p = {phone8(r.get('phone', '')) for r in cur}
    seen_n = {company_key(r.get('companyxx', '')) for r in cur
              if len(company_key(r.get('companyxx', ''))) >= 3}
    hist = load_history()
    removed_names = load_removed_names() | set(load_final_mines().keys())
    sup = build_suppression()
    cnt = Counter()
    for r in rows:
        cnt['total'] += 1
        if (r.get('datasource') or '').strip() not in CLEAN_SRC:
            cnt['sourcexxxxx'] += 1; continue
        cat = (r.get('xx') or '').strip()
        if cat not in EXT_CAT:
            cnt['xxxxx'] += 1; continue
        n = norm(r.get('companyxx', ''))
        if BAD_NAME.search(n):
            cnt['BAD_NAME'] += 1; continue
        if PRO_BLOCK.search(n):
            cnt['xxxx'] += 1; continue
        if NON_IND.search(n):
            cnt['medscixx'] += 1; continue
        if n in BLOCK_NAME:
            cnt['xxx'] += 1; continue
        if all_hit(r.get('companyxx', '')):
            cnt['xxxx'] += 1; continue
        if n in removed_names:
            cnt['xxxx/xxx'] += 1; continue
        p8 = phone8(r.get('phone', ''))
        if not p8:
            cnt['xx'] += 1; continue
        if p8 in seen_p:
            cnt['xxxxxx'] += 1; continue
        if p8 in hist:
            cnt['xxxx6x'] += 1; continue
        if p8 in sup:
            cnt['xxxx'] += 1; continue
        k = company_key(r.get('companyxx', ''))
        if k and len(k) >= 3 and k in seen_n:
            cnt['xxxxx'] += 1; continue
        if not soft_cat_ok(r):
            cnt['xxxxxx'] += 1; continue
        cnt['xxxx'] += 1
    print('===', label, 'xx', len(rows))
    for k in ['total', 'sourcexxxxx', 'xxxxx', 'BAD_NAME', 'xxxx', 'medscixx',
              'xxx', 'xxxx', 'xxxx/xxx', 'xx', 'xxxxxx',
              'xxxx6x', 'xxxx', 'xxxxx', 'xxxxxx', 'xxxx']:
        if cnt.get(k):
            print('  %-16s %d' % (k, cnt[k]))


if __name__ == '__main__':
    audit(POOL, 'xx backup')
    for p in ALT:
        if os.path.exists(p):
            audit(p, os.path.basename(p))
