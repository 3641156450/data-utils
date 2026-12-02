# -*- coding: utf-8 -*-
r"""最后一次全量复核：品牌诊断的误伤白名单（人工逐条核对）。

这 10 条被关键词误命中，人工判定为清白，保留不剔：
  - taikoo / tai koo shing 是香港地名（太古、太古城），不是品牌
  - pretec（工程公司）、pretty（美容公司）含 pret 子串
  - watches 规范化后含 swatch 子串（Ken's Watches / King'S Watch Co）
  - 三星台菜食堂：店名含「三星」，非 Samsung 电子
  - Korean Beauty 美甲店：korean beauty 是描述语，非品牌
  - Beauty Clinique：clinique 法语意为美容院，非倩碧品牌
"""
from _human2_bad_names import norm

KEEP = [
    'Pici Pasta Bar Taikoo Place',
    'PHI Coffee & Pancake Tai Koo',
    'Coucou Reserve (Tai Koo Shing)',
    'Trois Engineering Pretec Hongkong Limited',
    "Ken's Watches",
    '三星台菜食堂',
    'Love Pretty Beauty Company',
    'Korean Beauty《大埔大日子分店》美甲及植睫毛專門店',
    'A & V Beauty Clinique',
    "King'S Watch Co",
]
KEEP_SET = {norm(x) for x in KEEP}
