# -*- coding: utf-8 -*-
"""查 6 条人工实业白名单被哪道规则挡在候选外。"""
import csv, sys, os, re
sys.path.insert(0, '.')
from _v6_add_whitelist import V6_REAL_ADD
from _human2_bad_names import norm
from suppression_filter import build_suppression, phone8
from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history
from apply_human_review4_20261202 import load_removed_names
from rescreen_delivery_20261202 import classify, company_key
from sensitive_filter import sensitive_hit
from _v6_remove_list import hit_reason as v6
from _v5_remove_list import hit_reason as v5
from _v4_remove_list import hit_reason as v4
from apply_human_review3_20261202 import v3_residual
from _v3_added_bad import is_added_bad
from apply_v4_unicode_fix import BLOCK_24

WANT = ['hk united import and export trading limited', 'chi wo fresh fruit company',
        'united motors ltd', 'chung yuen electrical', 'china logistics group ltd',
        'lung kee metal']
PRO_BLOCK = re.compile(r'certified public|acctnts|accountants?|\bc\s*p\s*a\b|auditor|taxation|'
                       r'bookkeep|consultants?|\bexecutive\b|\bmgt\b|& associates|&\s*(?:co|company)\b', re.I)
NON_IND = re.compile(r'slimming|derma|clinic|medical|醫學|医学|oral|maxillofacial|\bsurg\b|\bdr\b|dentist|牙科|口腔|外科', re.I)
SOFT_CAT = {'商貿服务', '商贸服务', '专业服务', '设计服务'}
SOFT_ALLOW = re.compile(r'beaut|salon|nail|hair|skin|cosmet|parlour|spa\b|tan\b|\bfacial\b|massage|美容|美顏|美颜|美甲|美髮|美发|髮廊|发廊|皮膚|皮肤|化妝|化妆|彩妝|彩妆|護膚|护肤|纤体|纖體|瘦身')

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
cur = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
curp = {phone8(x.get('電話', '')) for x in cur}
curn = {company_key(x.get('公司名稱', '')) for x in cur}
hist = load_history()
sup = build_suppression()
rem = load_removed_names() | {norm(x) for x in BLOCK_24}
pool = list(csv.DictReader(open('data/hk_contacts_backup.csv', encoding='utf-8-sig')))
for r in pool:
    n = norm(r.get('公司名稱', ''))
    if n not in WANT:
        continue
    why = []
    if (r.get('數據源') or '').strip() not in CLEAN_SRC: why.append('非干净源:'+str(r.get('數據源')))
    p8 = phone8(r.get('電話',''))
    if p8 in curp: why.append('号在当前交付')
    if p8 in hist: why.append('号在历史')
    if n in curn or company_key(n) in curn: why.append('同名在当前')
    if BAD_NAME.search(n): why.append('BAD_NAME')
    if PRO_BLOCK.search(n): why.append('PRO_BLOCK')
    if NON_IND.search(n): why.append('NON_IND')
    if (r.get('類別') or '').strip() in SOFT_CAT and not SOFT_ALLOW.search(n): why.append('商贸段非美业')
    if v3_residual(n) or is_added_bad(n) or v4(n) or v5(n) or v6(n): why.append('六轮尺子')
    if n in rem: why.append('历史被剔名')
    if sensitive_hit(n,r.get('類別','')): why.append('敏感:'+str(sensitive_hit(n,r.get('類別',''))))
    h = classify(r,set(),set(),sup)
    if h: why.append('classify:'+h[0])
    print('%s | 类别=%s | 源=%s | 阻挡=%s' % (n, r.get('類別'), r.get('數據源'), why or '无阻挡(应可补)'))
