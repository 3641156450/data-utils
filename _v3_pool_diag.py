# -*- coding: utf-8 -*-
"""诊断补量池消耗：干净源记录在 backup 池里的总量/已用/剩余/过滤卡点。"""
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

POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
CUR = os.path.join(OUT, '20261202_10000.csv')
pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
cur = list(csv.DictReader(open(CUR, encoding='utf-8-sig')))
hist = load_history()
cur_p = {phone8(r.get('電話','')) for r in cur}
cur_n = {norm(r.get('公司名稱','')) for r in cur}

c = Counter()
for r in pool:
    src = (r.get('數據源') or '').strip()
    c['池总量']+=1
    if src not in CLEAN_SRC:
        c['非干净源']+=1; continue
    c['干净源']+=1
    if (r.get('類別') or '').strip() not in SAFE_CAT:
        c['类别不安全']+=1; continue
    if BAD_NAME.search(r.get('公司名稱','')):
        c['BAD_NAME命中']+=1; continue
    p = phone8(r.get('電話',''))
    if p in cur_p:
        c['已在当前交付']+=1; continue
    if p in hist:
        c['撞已交付6万']+=1; continue
    c['可用剩余']+=1
print('backup池消耗诊断:', dict(c))
print('当前交付干净源分布:', dict(Counter(r.get('數據源') for r in cur if r.get('數據源') in CLEAN_SRC)))
