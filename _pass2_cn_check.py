# -*- coding: utf-8 -*-
"""xxxxxxxxxxxxxxxxxxxx。"""
import csv, os
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
targets = ['xxx','xxxx','xxxx','xx','xx','xxxx','xxx','xxxx','xxxx',
           'xxxx','xxxx','xxxx','xxxx','xxxx','xxxx','xxxx',
           'xxxx','xxxx','xxxx','xxx','xxxx','xxxx']
idx = {}
for i, r in enumerate(rows, 1):
    idx.setdefault(r.get('companyxx', '').strip(), []).append((i, r.get('xx', ''), r.get('datasource', '')))
for nm in targets:
    if nm in idx:
        for rec in idx[nm]:
            print('xx', rec, nm)
