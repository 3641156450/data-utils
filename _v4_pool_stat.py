# -*- coding: utf-8 -*-
"""统计当前补量池经过全部过滤后的剩余候选，按类别/数据源分布。"""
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
seen_p = {phone8(r.get('電話','')) for r in rows}
seen_n = {company_key(r.get('公司名稱','')) for r in rows if len(company_key(r.get('公司名稱','')))>=3}

pool = list(csv.DictReader(open(os.path.join(DATA, 'hk_contacts_backup.csv'), encoding='utf-8-sig')))
ok = []
for r in pool:
    nm = decode_name(r.get('公司名稱',''))
    if (r.get('數據源') or '').strip() not in CLEAN_SRC: continue
    if BAD_NAME.search(nm) or PRO_BLOCK.search(nm): continue
    if v3_residual(nm) or is_added_bad(nm) or hit_reason(nm): continue
    if norm(nm) in removed_names or norm(nm) in BLOCK_24: continue
    if phone8(r.get('電話','')) in seen_p or phone8(r.get('電話','')) in hist: continue
    ok.append((r, nm))
print('粗筛 %d' % len(ok))
print('按类别', dict(Counter((r.get('類別') or '').strip() for r,_ in ok)))
print('按来源', dict(Counter((r.get('數據源') or '').strip() for r,_ in ok)))
print('按源+类')
for k,v in sorted(Counter(((r.get('數據源') or '').strip(), (r.get('類別') or '').strip()) for r,_ in ok).items()):
    print('  %s | %s | %d' % (k[0], k[1], v))

# 再过敏感/硬规则，看真正能补的实业
final = []
for r, nm in ok:
    if sensitive_hit(nm, r.get('類別','')): continue
    if classify(r, seen_p, seen_n, sup): continue
    final.append((r, nm))
print('过敏感+硬规则后 %d' % len(final))
print('按源+类(可补)')
for k,v in sorted(Counter(((r.get('數據源') or '').strip(), (r.get('類別') or '').strip()) for r,_ in final).items()):
    print('  %s | %s | %d' % (k[0], k[1], v))
print('制造/贸易/餐饮/建筑样例(前60):')
n=0
for r, nm in final:
    cat = (r.get('類別') or '').strip()
    if cat in {'制造','制造维修','贸易','餐饮食品','建筑工程','电子机电','服装纺织','珠宝首饰','物流运输','印刷包装'}:
        print('  %s | %s' % (cat, nm))
        n+=1
        if n>=60: break
print('实业样例数(截断前60) %d' % n)
