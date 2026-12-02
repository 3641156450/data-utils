# -*- coding: utf-8 -*-
"""
mine_sweep_r9.py — 第 9 轮: 数据质量深挖(新角度)
A. 隐形字符/标题粘连残渣(名字含 | · 【】抓取垃圾/首尾空白/零宽字符)
B. 主备表同电话不同公司名(跨表重复商户)
C. 协会源专项: 解析残渣名 / PDF 链接统计 / 数据源字段拼写审计
D. 邮箱怪异域名(TLD 黑名单 + JS库/CDN 域名)
E. 类别字段复核(R5 词表重跑确认 0)
用法: python mine_sweep_r9.py
"""
import csv
import os
import re
import sys
from collections import Counter
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

INVISIBLE = re.compile(r'[\u200b\u200c\u200d\ufeff\u00ad]')
JUNK_CHARS = re.compile(r'[|｜·•◆★☆→←▪▫◾◽©®™‼【】〖〗]')
JUNK_START = re.compile(r'^[【\[「『(（]?[行歡欢迎歡迎]', re.I)
PHONE_IN_NAME = re.compile(r'\d{4}\s*\d{4}|\+852')
BAD_TLD = re.compile(r'\.(xyz|top|click|link|loan|work|country|gq|cf|tk|ml|ga)$', re.I)
JS_DOMAIN = re.compile(r'milonic|gstatic|jquery|bootstrapcdn|cloudflare|w3schools|fontawesome|gravatar|wp\.com|disqus', re.I)


def nk(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())


def main():
    main_rows = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_main10000.csv'), encoding='utf-8-sig')))
    bak_rows = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_backup.csv'), encoding='utf-8-sig')))

    # ---- A. 隐形字符/粘连残渣 ----
    hits_a = []
    for label, rows in (('主表', main_rows), ('备用', bak_rows)):
        for r in rows:
            name = r['公司名稱']
            w = None
            if INVISIBLE.search(name):
                w = '隐形字符'
            elif JUNK_CHARS.search(name):
                w = f'粘连残渣[{JUNK_CHARS.search(name).group(0)}]'
            elif JUNK_START.search(name):
                w = '垃圾标题开头'
            elif name != name.strip():
                w = '首尾空白'
            elif PHONE_IN_NAME.search(name):
                w = '名字含电话'
            if w:
                hits_a.append((label, r, w))
    print(f'== A. 隐形字符/粘连残渣: {len(hits_a)} ==')
    for label, r, w in hits_a[:60]:
        print(f'  [{label}] {w} | [{r["公司名稱"][:55]}] | {r["電話"]}')
    if len(hits_a) > 60:
        print(f'  ...另 {len(hits_a) - 60} 条')

    # ---- B. 主备同号异名 ----
    ph_map = {}
    hits_b = []
    for r in main_rows:
        d8 = re.sub(r'\D', '', r['電話'])[-8:]
        ph_map.setdefault(d8, []).append(r)
    for r in bak_rows:
        d8 = re.sub(r'\D', '', r['電話'])[-8:]
        if d8 in ph_map:
            m0 = ph_map[d8][0]
            if nk(m0['公司名稱']) != nk(r['公司名稱']):
                hits_b.append((m0, r))
    print(f'\n== B. 主备同号异名: {len(hits_b)} ==')
    for m0, b0 in hits_b[:40]:
        print(f'  主[{m0["公司名稱"][:35]}] vs 备[{b0["公司名稱"][:35]}] | {m0["電話"]}')

    # ---- C. 协会源专项 ----
    assoc = [r for r in main_rows if 'hotfrog' not in (r['數據源'] or '').lower()]
    print(f'\n== C. 协会源 {len(assoc)} 条 ==')
    src_cnt = Counter(r['數據源'] for r in assoc)
    for k, v in src_cnt.most_common():
        print(f'  {k}: {v}')
    pdf_links = [r for r in assoc if r['來源鏈接'].lower().endswith('.pdf')]
    print(f'  PDF 直链: {len(pdf_links)} 条')
    for r in pdf_links[:10]:
        print(f'    - {r["數據源"]} | [{r["公司名稱"][:40]}] | {r["來源鏈接"][:70]}')
    # 协会源残渣名复查
    junk_assoc = [r for r in assoc if JUNK_START.search(r['公司名稱']) or JUNK_CHARS.search(r['公司名稱'])]
    print(f'  协会源残渣名: {len(junk_assoc)}')
    for r in junk_assoc[:10]:
        print(f'    - [{r["公司名稱"][:45]}] | {r["電話"]}')

    # ---- D. 邮箱怪异域名 ----
    hits_d = []
    for label, rows in (('主表', main_rows), ('备用', bak_rows)):
        for r in rows:
            mail = r['郵箱'].strip()
            if not mail or '@' not in mail:
                continue
            dom = mail.split('@', 1)[1].lower()
            if BAD_TLD.search(dom):
                hits_d.append((label, r, f'怪异TLD {dom}'))
            elif JS_DOMAIN.search(dom):
                hits_d.append((label, r, f'JS库域名 {dom}'))
    print(f'\n== D. 邮箱怪异域名: {len(hits_d)} ==')
    for label, r, w in hits_d[:30]:
        print(f'  [{label}] {w} | {r["公司名稱"][:35]} | {r["郵箱"]}')

    # ---- E. 类别字段复核 ----
    CAT_BAN = re.compile(
        r'醫|医疗|診|药|牙|护理|護理|安老|復康|康复|治療|治疗|律|法律|legal|law\b|'
        r'教育|學校|培训|培訓|學院|school|education|academy|tutor|'
        r'宗教|教会|教會|church|temple|福音|基督|'
        r'金融|銀行|银行|保險|保险|證券|证券|投資|投资|財務|财务|信貸|信贷|'
        r'financ|bank|insurance|securit|loan|mortgage|秘書|秘书|secretarial|'
        r'政府|government|gov\b', re.I)
    hits_e = [r for r in main_rows if CAT_BAN.search(r['類別'])]
    print(f'\n== E. 主表类别字段复核: {len(hits_e)} ==')

    print('\n[R9 判定用] 命中分类汇总: A=%d B=%d C_residue=%d D=%d E=%d' % (
        len(hits_a), len(hits_b), len(junk_assoc), len(hits_d), len(hits_e)))


if __name__ == '__main__':
    main()
