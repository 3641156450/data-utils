# -*- coding: utf-8 -*-
r"""xxxxxxxx：xxxxxxxxxx（xxxxxx）。

x 10 xxxxxxxx，xxxxxxx，xxxx：
  - taikoo / tai koo shing xthe regionxx（xx、xxx），xxxx
  - pretec（xxcompany）、pretty（xxcompany）x pret xx
  - watches xxxxx swatch xx（Ken's Watches / King'S Watch Co）
  - xxxxxx：xxx「xx」，x Samsung xx
  - Korean Beauty xxx：korean beauty xxxx，xxx
  - Beauty Clinique：clinique xxxxxxx，xxxxx
"""
from _human2_bad_names import norm

KEEP = [
    'Pici Pasta Bar Taikoo Place',
    'PHI Coffee & Pancake Tai Koo',
    'Coucou Reserve (Tai Koo Shing)',
    'Trois Engineering Pretec Hongkong Limited',
    "Ken's Watches",
    'xxxxxx',
    'Love Pretty Beauty Company',
    'Korean Beauty《xxxxxxx》xxxxxxxxx',
    'A & V Beauty Clinique',
    "King'S Watch Co",
]
KEEP_SET = {norm(x) for x in KEEP}
