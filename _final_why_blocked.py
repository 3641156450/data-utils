# -*- coding: utf-8 -*-
"""x 6 xxxxxxxxxxxxxxxxxx。"""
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

WANT = ['rg united import and export trading limited', 'chi wo fresh fruit company',
        'united motors ltd', 'chung yuen electrical', 'china logistics group ltd',
        'lung kee metal']
PRO_BLOCK = re.compile(r'certified public|acctnts|accountants?|\bc\s*p\s*a\b|auditor|taxation|'
                       r'bookkeep|consultants?|\bexecutive\b|\bmgt\b|& associates|&\s*(?:co|company)\b', re.I)
NON_IND = re.compile(r'slimming|derma|clinic|medical|medx|medsci|oral|maxillofacial|\bsurg\b|\bdr\b|dentist|xx|xx|xx', re.I)
SOFT_CAT = {'xxxx', 'xxxx', 'xxxx', 'xxxx'}
SOFT_ALLOW = re.compile(r'beaut|salon|nail|hair|skin|cosmet|parlour|spa\b|tan\b|\bfacial\b|massage|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx')

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
cur = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
curp = {phone8(x.get('phone', '')) for x in cur}
curn = {company_key(x.get('companyxx', '')) for x in cur}
hist = load_history()
sup = build_suppression()
rem = load_removed_names() | {norm(x) for x in BLOCK_24}
pool = list(csv.DictReader(open('data/rg_contacts_backup.csv', encoding='utf-8-sig')))
for r in pool:
    n = norm(r.get('companyxx', ''))
    if n not in WANT:
        continue
    why = []
    if (r.get('datasource') or '').strip() not in CLEAN_SRC: why.append('xxxsource:'+str(r.get('datasource')))
    p8 = phone8(r.get('phone',''))
    if p8 in curp: why.append('xxxxxx')
    if p8 in hist: why.append('xxxx')
    if n in curn or company_key(n) in curn: why.append('xxxxx')
    if BAD_NAME.search(n): why.append('BAD_NAME')
    if PRO_BLOCK.search(n): why.append('PRO_BLOCK')
    if NON_IND.search(n): why.append('NON_IND')
    if (r.get('xx') or '').strip() in SOFT_CAT and not SOFT_ALLOW.search(n): why.append('xxxxxx')
    if v3_residual(n) or is_added_bad(n) or v4(n) or v5(n) or v6(n): why.append('xxxx')
    if n in rem: why.append('xxxxx')
    if sensitive_hit(n,r.get('xx','')): why.append('xx:'+str(sensitive_hit(n,r.get('xx',''))))
    h = classify(r,set(),set(),sup)
    if h: why.append('classify:'+h[0])
    print('%s | xx=%s | source=%s | xx=%s' % (n, r.get('xx'), r.get('datasource'), why or 'xxx(xxx)'))
