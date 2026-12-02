# -*- coding: utf-8 -*-
r"""广谱连锁/大牌兜底扫描：用一批常见香港+国际连锁简繁别名扫当前交付件。"""
import csv
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))
from _human2_bad_names import norm
from _final_read_keep import KEEP_SET

WORDS = [
    '星巴克', 'starbucks', '必胜客', 'pizzahut', '肯德基', '麦当劳', 'mcdonald',
    '吉野家', 'yoshinoya', '萨莉亚', '喜茶', '奈雪', '蜜雪冰城', '海底捞',
    '太二', '绿茶餐厅', '汉堡王', 'burgerking', 'coach', 'michaelkors', 'gucci',
    'chanel', 'prada', 'armani', 'louisvuitton', 'hermes', '爱马仕', 'burberry',
    'versace', '范思哲', 'dior', '迪奥', 'fendi', 'celine', 'givenchy', '纪梵希',
    'balenciaga', '巴黎世家', 'nike', 'adidas', '阿迪达斯', 'newbalance',
    'skechers', '斯凯奇', 'converse', '匡威', 'uniqlo', '优衣库', 'zara',
    'forever21', 'dyson', '戴森', 'philips', '飞利浦', 'siemens', '西门子',
    'panasonic', 'sony', '索尼', 'hitachi', '日立', 'toshiba', '东芝',
    '满记', '滿記', '许留山', '許留山', '大家乐', '大家樂', '大快活', '美心',
    'maxims', 'cafe de coral', 'fairwood', '太兴', '太興', '翠华', '翠華',
    '添好运', '添好運', 'tim ho wan', '_point', 'point', '八达通', '八達通',
    'octopus', '港铁', '港鐵', 'mtr', 'csl', 'pccw', '電訊盈科', '中国联通',
    '中國聯通', 'china mobile', '中国移动', '和記', 'hutchison', '百佳',
    'parknshop', '惠康', 'wellcome', '屈臣氏', 'watsons', '万宁', '萬寧',
    'mannings', '莎莎', 'sasa', '卓悦', '卓越', 'bonjour', '周大福', '周生生',
    '六福', '周大生', '老凤祥', '老鳳祥', '李宁', '李寧', '安踏', '特步',
    '361度', '鸿星尔克', '達芙妮', 'daphne', '百丽', '百麗', 'belle',
]

cur = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
hits = []
for r in cur:
    nm = r.get('公司名稱', '')
    n = norm(nm).replace(' ', '')
    if norm(nm) in KEEP_SET:
        continue
    for w in WORDS:
        if w.replace(' ', '') in n:
            hits.append((nm, w))
            break
print('广谱兜底命中 %d 条' % len(hits))
for nm, w in hits:
    print('  %s  <- %s' % (nm, w))
