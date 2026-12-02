# -*- coding: utf-8 -*-
"""xxxxxxxxx：xcompanyxxxxxxxxxxx + xxxxxxx + xx + xx。"""
import argparse, csv, os, shutil, sys
from collections import Counter
sys.stdout = __import__('io').TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))
DATA = os.path.join(BASE, 'data')
BACKUP_DIR = os.path.join(BASE, 'backup')

import boss_rules
from rescreen_delivery_20261202 import read_xlsx, write_xlsx, classify, company_key
from suppression_filter import build_suppression, phone8
from sensitive_filter import sensitive_hit
from _human2_bad_names import bad_reason, norm
from _v3_added_bad import is_added_bad
from apply_human_review3_20261202 import v3_residual
from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history
from _v3_remove_list import V3_REMOVE

#
REMOVED_NAMES = set()
for _audit in ('human_review3_removed_20261202.csv',
               'human_review3_added_fix_20261202.csv'):
    _p = os.path.join(OUT, _audit)
    if os.path.exists(_p):
        for _r in csv.DictReader(open(_p, encoding='utf-8-sig')):
            REMOVED_NAMES.add(norm(_r.get('companyxx', '')))
#
REMOVED_NAMES.add(norm('xxx (xx)'))

CURRENT = os.path.join(OUT, '20261202_10000.xlsx')
POOL = os.path.join(DATA, 'rg_contacts_backup.csv')
AUDIT = os.path.join(OUT, 'human_review3_added_fix_20261202.csv')
TARGET = 10000

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    ok, issues = boss_rules.audit()
    if not ok:
        print('[xxxxxx]', issues); sys.exit(3)
    print('[xxxx] xx')

    head, rows = read_xlsx(CURRENT)
    hist = load_history()
    kept, removed = [], []
    for i, r in enumerate(rows, 1):
        if is_added_bad(r.get('companyxx', '')):
            removed.append((i, r))
        else:
            kept.append(r)
    print('xx %d | xx %d | xx %d' % (len(rows), len(removed), len(kept)))
    for i, r in removed:
        print('  x %d | %s' % (i, norm(r.get('companyxx', ''))))
    need = TARGET - len(kept)
    print('xx %d' % need)

    sup = build_suppression()
    seen_p = {phone8(r.get('phone','')) for r in kept}
    seen_n = {company_key(r.get('companyxx','')) for r in kept if len(company_key(r.get('companyxx','')))>=3}
    bad_p = {phone8(r.get('phone','')) for _, r in removed}
    bad_n = {norm(r.get('companyxx','')) for _, r in removed}

    EXT_CAT = {'xxxx','xxxx','xxxx','xxxx','xxxx',
               'mfg','mfgxx','xx','xxxx','xxxx',
               'xxxx','xxxx','xxxx','xxxx','xxxx'}
    pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
    cand = [r for r in pool
            if (r.get('datasource') or '').strip() in CLEAN_SRC
            and (r.get('xx') or '').strip() in EXT_CAT
            and not BAD_NAME.search(r.get('companyxx',''))
            and not v3_residual(r.get('companyxx',''))
            and not is_added_bad(r.get('companyxx',''))
            and norm(r.get('companyxx','')) not in REMOVED_NAMES
            and phone8(r.get('phone','')) not in seen_p
            and phone8(r.get('phone','')) not in hist
            and phone8(r.get('phone','')) not in bad_p
            and norm(r.get('companyxx','')) not in bad_n]
    print('xx %d' % len(cand))
    added, skip = [], Counter()
    for r in cand:
        if len(added) >= need: break
        name = r.get('companyxx','')
        if bad_reason(name): skip['xxxxxxx']+=1; continue
        if v3_residual(name): skip['xxxxxxx']+=1; continue
        if is_added_bad(name): skip['xxxxxx']+=1; continue
        if norm(name) in REMOVED_NAMES: skip['xxxxx']+=1; continue
        why = sensitive_hit(name, r.get('xx',''))
        if why: skip['xx']+=1; continue
        hit = classify(r, seen_p, seen_n, sup)
        if hit: skip['xxx']+=1; continue
        added.append(r)
        seen_p.add(phone8(r.get('phone','')))
        k = company_key(name)
        if k and len(k)>=3: seen_n.add(k)
    print('xx %d | xx %s' % (len(added), dict(skip)))
    for r in added:
        print('  x %s | %s' % ((r.get('xx') or '').strip(), norm(r.get('companyxx',''))))
    final = kept + added
    if len(added) < need:
        print('[xxxx] xxx'); sys.exit(2)

    print('\n===== xx =====')
    cp, cn, bad = set(), set(), Counter()
    for r in final:
        if bad_reason(r.get('companyxx','')): bad['xxxxxxx']+=1; continue
        if v3_residual(r.get('companyxx','')): bad['xxxxxxx']+=1; continue
        if is_added_bad(r.get('companyxx','')): bad['xxxxxx']+=1; continue
        if norm(r.get('companyxx','')) in REMOVED_NAMES: bad['xxxxx']+=1; continue
        if sensitive_hit(r.get('companyxx',''), r.get('xx','')): bad['xx']+=1; continue
        hit = classify(r, cp, cn, sup)
        if hit: bad[hit[0]]+=1; continue
        cp.add(phone8(r.get('phone','')))
        k = company_key(r.get('companyxx',''))
        if k and len(k)>=3: cn.add(k)
    print('xx %d %s' % (sum(bad.values()), dict(bad)))
    phones = [phone8(r.get('phone','')) for r in final]
    clash = sum(1 for p in phones if p in hist)
    print('xxx %d/%d | xx %d | xxxx %d' % (
        len(set(phones)), len(phones), sum(1 for p in phones if not p), clash))
    if bad or clash or len(set(phones))!=len(phones) or len(final)!=TARGET:
        print('[xxxx] xxx'); sys.exit(2)
    if args.dry_run:
        print('[dry-run] xxx'); return

    os.makedirs(BACKUP_DIR, exist_ok=True)
    for ext in ('xlsx','csv'):
        src = os.path.join(OUT, '20261202_10000.'+ext)
        dst = os.path.join(BACKUP_DIR, '20261202_10000_pre_addfix.'+ext)
        if not os.path.exists(dst): shutil.copy2(src, dst)
    csv_path = os.path.join(OUT, '20261202_10000.csv')
    tmp = csv_path+'.tmp'
    with open(tmp,'w',encoding='utf-8-sig',newline='') as f:
        w = csv.DictWriter(f, fieldnames=head, extrasaction='ignore'); w.writeheader(); w.writerows(final)
    os.replace(tmp, csv_path)
    write_xlsx(os.path.join(OUT,'20261202_10000.xlsx'), head, final)
    t = AUDIT+'.tmp'
    with open(t,'w',encoding='utf-8-sig',newline='') as f:
        w = csv.writer(f); w.writerow(['xxx','companyxx','phone','xsourcexx'])
        for i,r in removed: w.writerow([i, norm(r.get('companyxx','')), r.get('phone',''), r.get('xsourcexx','')])
    os.replace(t, AUDIT)
    print('\nxxxxxx | xx %d x' % len(removed))

if __name__ == '__main__':
    main()
