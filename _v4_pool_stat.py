# -*- coding: utf-8 -*-
"""xxxxxxxxxxxxxxxxxxx，xxx/datasourcexx。"""
import csv, os, re, sys
from collections import Counter
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))
DATA = os.path.join(BASE, 'data')

from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history
from suppression_filter import phone8
from _human2_bad_names import norm
from _v4_unicode_fix_data import decode_name
from apply_v4_unicode_fix import PRO_BLOCK, BLOCK_24
from apply_human_review4_20261202 import load_removed_names
from apply_human_review3_20261202 import v3_residual
from _v3_added_bad import is_added_bad
from _v4_remove_list import hit_reason
from rescreen_delivery_20261202 import read_xlsx, classify, company_key
from suppression_filter import build_suppression
from sensitive_filter import sensitive_hit

head, rows = read_xlsx(os.path.join(OUT, '20261202_10000.xlsx'))
hist = load_history()
removed_names = load_removed_names()
sup = build_suppression()
seen_p = {phone8(r.get('phone','')) for r in rows}
seen_n = {company_key(r.get('companyxx','')) for r in rows if len(company_key(r.get('companyxx','')))>=3}

pool = list(csv.DictReader(open(os.path.join(DATA, 'rg_contacts_backup.csv'), encoding='utf-8-sig')))
ok = []
for r in pool:
    nm = decode_name(r.get('companyxx',''))
    if (r.get('datasource') or '').strip() not in CLEAN_SRC: continue
    if BAD_NAME.search(nm) or PRO_BLOCK.search(nm): continue
    if v3_residual(nm) or is_added_bad(nm) or hit_reason(nm): continue
    if norm(nm) in removed_names or norm(nm) in BLOCK_24: continue
    if phone8(r.get('phone','')) in seen_p or phone8(r.get('phone','')) in hist: continue
    ok.append((r, nm))
print('xfilter %d' % len(ok))
print('xxx', dict(Counter((r.get('xx') or '').strip() for r,_ in ok)))
print('xxsource', dict(Counter((r.get('datasource') or '').strip() for r,_ in ok)))
print('xsource+x')
for k,v in sorted(Counter(((r.get('datasource') or '').strip(), (r.get('xx') or '').strip()) for r,_ in ok).items()):
    print('  %s | %s | %d' % (k[0], k[1], v))

#
final = []
for r, nm in ok:
    if sensitive_hit(nm, r.get('xx','')): continue
    if classify(r, seen_p, seen_n, sup): continue
    final.append((r, nm))
print('xxx+xxxx %d' % len(final))
print('xsource+x(xx)')
for k,v in sorted(Counter(((r.get('datasource') or '').strip(), (r.get('xx') or '').strip()) for r,_ in final).items()):
    print('  %s | %s | %d' % (k[0], k[1], v))
print('mfg/xx/xx/xxxx(x60):')
n=0
for r, nm in final:
    cat = (r.get('xx') or '').strip()
    if cat in {'mfg','mfgxx','xx','xxxx','xxxx','xxxx','xxxx','xxxx','xxxx','xxxx'}:
        print('  %s | %s' % (cat, nm))
        n+=1
        if n>=60: break
print('xxxxx(xxx60) %d' % n)
