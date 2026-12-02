# -*- coding: utf-8 -*-
"""最终人工复核：从写盘后的当前交付件导出逐条清单（unicode 名解码），按行号顺序。"""
import csv, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')

def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')

p = os.path.join(OUT, '_readall_final.txt')
with open(p, 'w', encoding='utf-8') as f:
    f.write('行号|类别|公司名|来源\n')
    for i, r in enumerate(rows, 1):
        f.write('%d|%s|%s|%s\n' % (
            i,
            r.get('類別', ''),
            dec(r.get('公司名稱', '')),
            (r.get('數據源') or '').replace(' HK ', '').replace('开放POI', '')))
print('导出 %d 行 -> %s' % (len(rows), p))
