# -*- coding: utf-8 -*-
r"""补量池分层诊断：逐关卡统计淘汰数，找可补实业余量。"""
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

EXT_CAT = {'制造', '制造维修', '贸易', '电子机电', '建筑工程',
           '服装纺织', '珠宝首饰', '物流运输', '印刷包装', '餐饮食品',
           '商貿服务', '商贸服务', '专业服务', '美容美发', '设计服务'}

POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
ALT = [
    os.path.join(OUT, '交付候选_newsource_20261202.csv'),
    os.path.join(OUT, '交付候选_10000_20261202.csv'),
]
CUR = os.path.join(OUT, '20261202_10000.csv')


def audit(pool_path, label):
    rows = list(csv.DictReader(open(pool_path, encoding='utf-8-sig')))
    cur = list(csv.DictReader(open(CUR, encoding='utf-8-sig')))
    seen_p = {phone8(r.get('電話', '')) for r in cur}
    seen_n = {company_key(r.get('公司名稱', '')) for r in cur
              if len(company_key(r.get('公司名稱', ''))) >= 3}
    hist = load_history()
    removed_names = load_removed_names() | set(load_final_mines().keys())
    sup = build_suppression()
    cnt = Counter()
    for r in rows:
        cnt['total'] += 1
        if (r.get('數據源') or '').strip() not in CLEAN_SRC:
            cnt['源不在白名单'] += 1; continue
        cat = (r.get('類別') or '').strip()
        if cat not in EXT_CAT:
            cnt['类别非实业'] += 1; continue
        n = norm(r.get('公司名稱', ''))
        if BAD_NAME.search(n):
            cnt['BAD_NAME'] += 1; continue
        if PRO_BLOCK.search(n):
            cnt['会计专业'] += 1; continue
        if NON_IND.search(n):
            cnt['医学边界'] += 1; continue
        if n in BLOCK_NAME:
            cnt['含糊名'] += 1; continue
        if all_hit(r.get('公司名稱', '')):
            cnt['六轮尺子'] += 1; continue
        if n in removed_names:
            cnt['历史被剔/本轮剔'] += 1; continue
        p8 = phone8(r.get('電話', ''))
        if not p8:
            cnt['空号'] += 1; continue
        if p8 in seen_p:
            cnt['撞当前交付件'] += 1; continue
        if p8 in hist:
            cnt['撞已交付6万'] += 1; continue
        if p8 in sup:
            cnt['撞抑制表'] += 1; continue
        k = company_key(r.get('公司名稱', ''))
        if k and len(k) >= 3 and k in seen_n:
            cnt['同名撞当前'] += 1; continue
        if not soft_cat_ok(r):
            cnt['商贸段非美业'] += 1; continue
        cnt['可补候选'] += 1
    print('===', label, '行数', len(rows))
    for k in ['total', '源不在白名单', '类别非实业', 'BAD_NAME', '会计专业', '医学边界',
              '含糊名', '六轮尺子', '历史被剔/本轮剔', '空号', '撞当前交付件',
              '撞已交付6万', '撞抑制表', '同名撞当前', '商贸段非美业', '可补候选']:
        if cnt.get(k):
            print('  %-16s %d' % (k, cnt[k]))


if __name__ == '__main__':
    audit(POOL, '主池 backup')
    for p in ALT:
        if os.path.exists(p):
            audit(p, os.path.basename(p))
