# -*- coding: utf-8 -*-
"""xxxxxxxxxxxxxxxxxxxxxxxx。"""
import csv, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
extra = ['Joy & Peace','Joy and Peace','Jipi Japa','Satami','Samsonite Repair Centre',
    'Shoesway','IPSA','Lacoste',"Levi's",'Levi Strauss','Nike','Adidas','Uniqlo','Muji',
    'H&M','Zara','Forever 21','G2000','Bossini','Baleno','Watsons','xxx','Sa Sa','xx',
    'Sasa','xx','xx','Colourmix','xx','xxx','xxx','xxx','Patek','Rolex',
    'Tudor','Cartier','Bvlgari','Montblanc','Longines','Tissot','Rado','Tag Heuer',
    'IPSA','Jurlique','Aesop','Loccitane','L\'Occitane','The Body Shop','Body Shop',
    'Bath & Body Works','Victoria\'s Secret','Abercrombie','Hollister','Superdry',
    'Tommy Hilfiger','Calvin Klein','Armani Exchange','Guess','Levi',
]
idx = {}
for i, r in enumerate(rows, 1):
    idx.setdefault(dec(r.get('companyxx', '')).strip(), []).append((i, r.get('xx', '')))
for nm in extra:
    if nm in idx:
        for i, cat in idx[nm]:
            print('xx %d %s [%s]' % (i, nm, cat))
