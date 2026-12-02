# -*- coding: utf-8 -*-
"""xxxxxxx：xxxxxxx(companyx)xx + xxsourcexx + xxxx + xxxx。

xxxxxxx：
  - xxxxxcompanyx(xx \\uXXXX xxx/xxxx)，xxxxxxxxx。
  - xxxxxxxxxxxxxphonexcompanyx，xx"xxxxxx"。
  - xxxxx bad_reason / sensitive_hit / classify xxxx。

xx：
  python -X utf8 apply_human_review2_20261202.py --dry-run
  python -X utf8 apply_human_review2_20261202.py
"""
import argparse
import csv
import os
import re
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

CURRENT = os.path.join(OUT, '20261202_10000.xlsx')
POOL = os.path.join(DATA, 'rg_contacts_backup.csv')
HISTORY = os.path.join(DATA, 'delivered_history.txt')
DEDUCED = os.path.join(DATA, 'rg_contacts_deliver_60000.csv')
AUDIT = os.path.join(OUT, 'human_review2_removed_20261202.csv')
TARGET = 10000

CLEAN_SRC = {
    'SiteE RG xxxx', 'SiteA RG xxxx', 'OpenStreetMap POI',
    'SiteB RG B2Bxx', 'SiteF RG xx', 'RG xxxxxx',
}
SAFE_CAT = {
    'xxxx', 'mfg', 'mfgxx', 'xx', 'xxxx', 'xxxx',
    'xxxx', 'xxxx', 'xxxx', 'xxxx',
}
BAD_NAME = re.compile(
    r'med|med|xx|medical|medical|clinic|clinic|hospital|hospital|biotech|pharma|health|cancer|clinic|'
    r'dental|xx|xx|rehabilitation|endoscopy|xx|xxx|'
    r'finance|xx|xx|xx|xx|xx|xx|bank|bank|asset|capital|finance|bank|'
    r'money|payment|pay\b|cash|crypto|investment|investment|insurance|insurance|'
    r'education|school|school|school|education|english|language|xx|xx|training|training|'
    r'xx|xx|institut|academy|university|university|'
    r'x|x|x|x|xx|church|church|xx|xx|xx|gospel|church|christian|'
    r'buddhis|xx|bethel|'
    r'association|association|chamber|chamber|xx|xx|association|society|government|government|department|'
    r'xx|xx|green@|xx|donor|funeral|funeral|xx|xx|xx|xx|x|x|'
    r'xx|xx|accountant|\bcpa\b|lawyer|lawyer|lawyer|secretary|secretary|secretar|'
    r'xxx|travel|tour|realestate|realestate|xx|xx|realestate',
    re.I,
)


def load_history():
    h = set()
    for p in (HISTORY, DEDUCED):
        if os.path.exists(p):
            with open(p, encoding='utf-8', errors='ignore') as f:
                for line in f:
                    d = phone8(line)
                    if d:
                        h.add(d)
    return h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--show-all', action='store_true', help='xxxxxxxxxxxxx')
    args = ap.parse_args()

    ok, issues = boss_rules.audit()
    if not ok:
        print('[xxxxxx]', issues)
        sys.exit(3)
    print('[xxxx] xx')

    head, rows = read_xlsx(CURRENT)
    print('xxxxx %d x' % len(rows))
    hist = load_history()

#
    kept, removed, removed_clash = [], [], []
    for i, r in enumerate(rows, 1):
        res = bad_reason(r.get('companyxx', ''))
        if res:
            removed.append((i, r, '%s / %s' % (res[0], res[1])))
        elif phone8(r.get('phone', '')) in hist:
            removed_clash.append((i, r, 'xxxxxxx'))
        else:
            kept.append(r)
    print('xx %d (xxxx) + %d (xxxx) | xx %d' % (
        len(removed), len(removed_clash), len(kept)))
    for i, r, why in removed[:12]:
        print('  x %d | %s | %s' % (i, norm(r.get('companyxx', '')), why))
    if len(removed) > 12:
        print('  ... xx %d xxxx' % (len(removed) - 12))

    need = TARGET - len(kept)
    print('xx %d x' % need)

    sup = build_suppression()
    seen_p = {phone8(r.get('phone', '')) for r in kept}
    seen_n = {company_key(r.get('companyxx', '')) for r in kept
              if len(company_key(r.get('companyxx', ''))) >= 3}
#
    bad_p = {phone8(r.get('phone', '')) for _, r, _ in removed + removed_clash}
    bad_n = {norm(r.get('companyxx', '')) for _, r, _ in removed + removed_clash}

#
    pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
    cand = [r for r in pool
            if (r.get('datasource') or '').strip() in CLEAN_SRC
            and (r.get('xx') or '').strip() in SAFE_CAT
            and not BAD_NAME.search(r.get('companyxx', ''))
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
            skip_cnt['xxxxxx'] += 1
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
    print('xx %d | xx %s | sourcexx %s' % (
        len(added), dict(skip_cnt),
        dict(Counter((r.get('datasource') or '').strip() for r in added))))
    print('xxxxxx %s' % dict(Counter((r.get('xx') or '').strip() for r in added)))
    print('xxxx(x8):')
    if args.show_all:
        for j, r in enumerate(added, 1):
            print('  %d|%s|%s|%s' % (j, (r.get('xx') or '').strip(),
                                      r.get('companyxx', ''), (r.get('datasource') or '').strip()))
    for r in ([] if args.show_all else added[:8]):
        print('  %s | %s | %s' % ((r.get('xx') or '').strip(),
                                  r.get('companyxx', ''), (r.get('datasource') or '').strip()))

    final = kept + added
    if len(added) < need:
        print('[xxxx] x %d x, xxx' % (need - len(added)))
        sys.exit(2)

#
    print('\n===== xxxx =====')
    cp, cn, bad = set(), set(), Counter()
    for r in final:
        res = bad_reason(r.get('companyxx', ''))
        if res:
            bad['xxxxxx'] += 1
            continue
        why = sensitive_hit(r.get('companyxx', ''), r.get('xx', ''))
        if why:
            bad['xx'] += 1
            continue
        hit = classify(r, cp, cn, sup)
        if hit:
            bad[hit[0]] += 1
            continue
        cp.add(phone8(r.get('phone', '')))
        k = company_key(r.get('companyxx', ''))
        if k and len(k) >= 3:
            cn.add(k)
    print('xx %d %s' % (sum(bad.values()), dict(bad)))
    phones = [phone8(r.get('phone', '')) for r in final]
    print('xxx %d/%d | xx %d' % (len(set(phones)), len(phones),
                                    sum(1 for p in phones if not p)))
    clash = sum(1 for p in phones if p in hist)
    print('xxxxx %d' % clash)

    if bad or clash or len(set(phones)) != len(phones) or len(final) != TARGET:
        print('[xxxx] xxx')
        sys.exit(2)

    if args.dry_run:
        print('\n[dry-run] xxx')
        return

#
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = '20261202_10000_pre_human2'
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
    print('xxxx -> human_review2_removed_20261202.csv (%d x)' % (
        len(removed) + len(removed_clash)))


if __name__ == '__main__':
    main()
