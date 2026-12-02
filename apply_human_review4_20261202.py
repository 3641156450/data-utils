# -*- coding: utf-8 -*-
"""xxxxxxxxxxx：xxxxxxxxxx + xxsourcexx + xxxx + xxxx。

xxxxxxx：
  - xxxxxxcompanyxxxx（hit_reason），xxxx——xxxxxxxxxx。
  - xxxxxxxxxx REMOVED_NAMES，xxxfilter/xx/xxxxxxx，xxx。
  - xxxxx bad_reason / sensitive_hit / classify xx，xx hit_reason(xxx)。

xx：
  python -X utf8 apply_human_review4_20261202.py --dry-run
  python -X utf8 apply_human_review4_20261202.py --dry-run --show-all
  python -X utf8 apply_human_review4_20261202.py
"""
import argparse
import csv
import os
import shutil
import sys
from collections import Counter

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
from _v4_remove_list import hit_reason
from apply_human_review3_20261202 import v3_residual
from _v3_added_bad import is_added_bad
from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history

CURRENT = os.path.join(OUT, '20261202_10000.xlsx')
POOL = os.path.join(DATA, 'rg_contacts_backup.csv')
AUDIT = os.path.join(OUT, 'human_review4_removed_20261202.csv')
TARGET = 10000

#
AUDITS = (
    'sensitive_removed_20261202.csv',
    'human_review_removed_20261202.csv',
    'human_review2_removed_20261202.csv',
    'human_review3_removed_20261202.csv',
    'human_review3_added_fix_20261202.csv',
)


def load_removed_names():
    s = set()
    for fn in AUDITS:
        p = os.path.join(OUT, fn)
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                nm = norm(r.get('companyxx', ''))
                if nm:
                    s.add(nm)
#
    s.add(norm('xxx (xx)'))
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--show-all', action='store_true')
    args = ap.parse_args()

    ok, issues = boss_rules.audit()
    if not ok:
        print('[xxxxxx]', issues)
        sys.exit(3)
    print('[xxxx] xx')

    head, rows = read_xlsx(CURRENT)
    print('xxxxx %d x' % len(rows))
    hist = load_history()
    removed_names = load_removed_names()
    print('xxxxxx %d x' % len(removed_names))

#
    kept, removed, removed_clash = [], [], []
    for i, r in enumerate(rows, 1):
        why = hit_reason(r.get('companyxx', ''))
        if why:
            removed.append((i, r, 'xxxxxxx / ' + why))
        elif phone8(r.get('phone', '')) in hist:
            removed_clash.append((i, r, 'xxxxxxx'))
        else:
            kept.append(r)
    print('xx %d (xxxxx) + %d (xxxx) | xx %d' % (
        len(removed), len(removed_clash), len(kept)))
    for i, r, why in removed:
        print('  x %5d | %-14s | %s | %s' % (
            i, why, norm(r.get('companyxx', '')), r.get('phone', '')))
    for i, r, why in removed_clash:
        print('  x %5d | xxxx | %s | %s' % (
            i, norm(r.get('companyxx', '')), r.get('phone', '')))

    need = TARGET - len(kept)
    print('xx %d x' % need)

    sup = build_suppression()
    seen_p = {phone8(r.get('phone', '')) for r in kept}
    seen_n = {company_key(r.get('companyxx', '')) for r in kept
              if len(company_key(r.get('companyxx', ''))) >= 3}
    bad_p = {phone8(r.get('phone', '')) for _, r, _ in removed + removed_clash}
    bad_n = {norm(r.get('companyxx', '')) for _, r, _ in removed + removed_clash}

#
    EXT_CAT = {'xxxx', 'xxxx', 'xxxx', 'xxxx', 'xxxx',
               'mfg', 'mfgxx', 'xx', 'xxxx', 'xxxx',
               'xxxx', 'xxxx', 'xxxx', 'xxxx', 'xxxx'}
    pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
    cand = [r for r in pool
            if (r.get('datasource') or '').strip() in CLEAN_SRC
            and (r.get('xx') or '').strip() in EXT_CAT
            and not BAD_NAME.search(r.get('companyxx', ''))
            and not v3_residual(r.get('companyxx', ''))
            and not is_added_bad(r.get('companyxx', ''))
            and not hit_reason(r.get('companyxx', ''))
            and norm(r.get('companyxx', '')) not in removed_names
            and phone8(r.get('phone', '')) not in seen_p
            and phone8(r.get('phone', '')) not in hist
            and phone8(r.get('phone', '')) not in bad_p
            and norm(r.get('companyxx', '')) not in bad_n]
    print('xxsourcexx(xfilter) %d x' % len(cand))

    added, skip_cnt = [], Counter()
    for r in cand:
        if len(added) >= need:
            break
        name = r.get('companyxx', '')
        if bad_reason(name):
            skip_cnt['xxxxxxx'] += 1
            continue
        if v3_residual(name):
            skip_cnt['xxxxxxx'] += 1
            continue
        if is_added_bad(name):
            skip_cnt['xxxxxx'] += 1
            continue
        if hit_reason(name):
            skip_cnt['xxxxxxx'] += 1
            continue
        if norm(name) in removed_names:
            skip_cnt['xxxxx'] += 1
            continue
        why = sensitive_hit(name, r.get('xx', ''))
        if why:
            skip_cnt['xx'] += 1
            continue
        hit = classify(r, seen_p, seen_n, sup)
        if hit:
            skip_cnt['xxx'] += 1
            continue
        added.append(r)
        seen_p.add(phone8(r.get('phone', '')))
        k = company_key(name)
        if k and len(k) >= 3:
            seen_n.add(k)
    print('xx %d | xx %s' % (len(added), dict(skip_cnt)))
    print('xxsourcexx %s' % dict(Counter((r.get('datasource') or '').strip() for r in added)))
    print('xxxxxx %s' % dict(Counter((r.get('xx') or '').strip() for r in added)))
    print('xxxx%s:' % ('(xx)' if args.show_all else '(x15)'))
    for r in (added if args.show_all else added[:15]):
        print('  %s | %s | %s' % ((r.get('xx') or '').strip(),
                                  norm(r.get('companyxx', '')), (r.get('datasource') or '').strip()))

    final = kept + added
    if len(added) < need:
        print('[xxxx] x %d x, xxx' % (need - len(added)))
        sys.exit(2)

#
    print('\n===== xxxx =====')
    cp, cn, bad = set(), set(), Counter()
    for r in final:
        nm = r.get('companyxx', '')
        if bad_reason(nm):
            bad['xxxxxxx'] += 1
            continue
        if v3_residual(nm):
            bad['xxxxxxx'] += 1
            continue
        if is_added_bad(nm):
            bad['xxxxxx'] += 1
            continue
        why4 = hit_reason(nm)
        if why4:
            bad['xxxxxxx:' + why4] += 1
            continue
        if norm(nm) in removed_names:
            bad['xxxxx'] += 1
            continue
        why = sensitive_hit(nm, r.get('xx', ''))
        if why:
            bad['xx'] += 1
            continue
        hit = classify(r, cp, cn, sup)
        if hit:
            bad[hit[0]] += 1
            continue
        cp.add(phone8(r.get('phone', '')))
        k = company_key(nm)
        if k and len(k) >= 3:
            cn.add(k)
    print('xx %d %s' % (sum(bad.values()), dict(bad)))
    phones = [phone8(r.get('phone', '')) for r in final]
    clash = sum(1 for p in phones if p in hist)
    print('xxx %d/%d | xx %d | xxxx %d' % (
        len(set(phones)), len(phones), sum(1 for p in phones if not p), clash))

    if bad or clash or len(set(phones)) != len(phones) or len(final) != TARGET:
        print('[xxxx] xxx')
        sys.exit(2)

    if args.dry_run:
        print('\n[dry-run] xxx')
        return

#
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = '20261202_10000_pre_human4'
    for ext in ('xlsx', 'csv'):
        src = os.path.join(OUT, '20261202_10000.' + ext)
        dst = os.path.join(BACKUP_DIR, stamp + '.' + ext)
        if not os.path.exists(dst):
            shutil.copy2(src, dst)

    csv_path = os.path.join(OUT, '20261202_10000.csv')
    tmp = csv_path + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=head, extrasaction='ignore')
        w.writeheader()
        w.writerows(final)
    os.replace(tmp, csv_path)
    write_xlsx(os.path.join(OUT, '20261202_10000.xlsx'), head, final)

#
    t = AUDIT + '.tmp'
    with open(t, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['xxx', 'companyxx', 'phone', 'xxxx', 'xsourcexx'])
        for i, r, why in removed + removed_clash:
            w.writerow([i, norm(r.get('companyxx', '')), r.get('phone', ''),
                        why, r.get('xsourcexx', '')])
    os.replace(t, AUDIT)
    print('\nxxxx -> 20261202_10000.xlsx/.csv')
    print('xxxx -> human_review4_removed_20261202.csv (%d x)' % (
        len(removed) + len(removed_clash)))


if __name__ == '__main__':
    main()
