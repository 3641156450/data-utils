# -*- coding: utf-8 -*-
"""xxxxxxx：xxsourcexxx backup xxxxx/xx/xx/xxxx。"""
import csv, os, sys, io
from collections import Counter
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
OUT = os.path.abspath(os.path.join(BASE, '..'))
sys.path.insert(0, BASE)
from suppression_filter import phone8
from apply_human_review2_20261202 import CLEAN_SRC, SAFE_CAT, BAD_NAME, load_history
from rescreen_delivery_20261202 import read_xlsx
from _human2_bad_names import norm
from _v3_remove_list import V3_REMOVE

POOL = os.path.join(DATA, 'rg_contacts_backup.csv')
CUR = os.path.join(OUT, '20261202_10000.csv')
pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
cur = list(csv.DictReader(open(CUR, encoding='utf-8-sig')))
hist = load_history()
cur_p = {phone8(r.get('phone','')) for r in cur}
cur_n = {norm(r.get('companyxx','')) for r in cur}

c = Counter()
for r in pool:
    src = (r.get('datasource') or '').strip()
    c['xxx']+=1
    if src not in CLEAN_SRC:
        c['xxxsource']+=1; continue
    c['xxsource']+=1
    if (r.get('xx') or '').strip() not in SAFE_CAT:
        c['xxxxx']+=1; continue
    if BAD_NAME.search(r.get('companyxx','')):
        c['BAD_NAMExx']+=1; continue
    p = phone8(r.get('phone',''))
    if p in cur_p:
        c['xxxxxx']+=1; continue
    if p in hist:
        c['xxxx6x']+=1; continue
    c['xxxx']+=1
print('backupxxxxx:', dict(c))
print('xxxxxxsourcexx:', dict(Counter(r.get('datasource') for r in cur if r.get('datasource') in CLEAN_SRC)))
