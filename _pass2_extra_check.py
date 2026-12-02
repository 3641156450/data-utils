# -*- coding: utf-8 -*-
"""核查第二遍读清单时可能漏掉的品牌名是否在交付件里。"""
import csv, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
extra = ['Joy & Peace','Joy and Peace','Jipi Japa','Satami','Samsonite Repair Centre',
    'Shoesway','IPSA','Lacoste',"Levi's",'Levi Strauss','Nike','Adidas','Uniqlo','Muji',
    'H&M','Zara','Forever 21','G2000','Bossini','Baleno','Watsons','屈臣氏','Sa Sa','莎莎',
    'Sasa','卓悅','卓悦','Colourmix','六福','周大福','周生生','謝瑞麟','Patek','Rolex',
    'Tudor','Cartier','Bvlgari','Montblanc','Longines','Tissot','Rado','Tag Heuer',
    'IPSA','Jurlique','Aesop','Loccitane','L\'Occitane','The Body Shop','Body Shop',
    'Bath & Body Works','Victoria\'s Secret','Abercrombie','Hollister','Superdry',
    'Tommy Hilfiger','Calvin Klein','Armani Exchange','Guess','Levi',
]
idx = {}
for i, r in enumerate(rows, 1):
    idx.setdefault(dec(r.get('公司名稱', '')).strip(), []).append((i, r.get('類別', '')))
for nm in extra:
    if nm in idx:
        for i, cat in idx[nm]:
            print('命中 %d %s [%s]' % (i, nm, cat))
