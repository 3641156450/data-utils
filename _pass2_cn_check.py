# -*- coding: utf-8 -*-
"""核查中文短名里疑似连锁品牌是否仍在交付件。"""
import csv, os
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
targets = ['佐丹奴','八方雲集','元绿寿司','千两','千両','乐天皇朝','何洪记','凱施餅店','凯施饼店',
           '上海姥姥','上海婆婆','九记牛腩','一鳴拉麵','乐天冰室','全家風味','世家百貨',
           '凯柏冰室','中國冰室','健康工房','上海厅','三洋餐厅','三洋餐廳']
idx = {}
for i, r in enumerate(rows, 1):
    idx.setdefault(r.get('公司名稱', '').strip(), []).append((i, r.get('類別', ''), r.get('數據源', '')))
for nm in targets:
    if nm in idx:
        for rec in idx[nm]:
            print('命中', rec, nm)
