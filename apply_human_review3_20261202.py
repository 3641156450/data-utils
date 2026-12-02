# -*- coding: utf-8 -*-
"""xxxxxxxxx：xxxxxxxxxxxx + xxsourcexx + xx + xxxx。

xxxxxx + xxxxxxx：
  bad_reason(xxx) / sensitive_hit / classify / v3_residual(xxxxx)
xxxx：xxxxxxxcompanyxxxxxxx，xxxxxxx。

xx：
  python -X utf8 apply_human_review3_20261202.py --dry-run
  python -X utf8 apply_human_review3_20261202.py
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
from _v3_remove_list import V3_REMOVE
from apply_human_review2_20261202 import (
    load_history, CLEAN_SRC, SAFE_CAT, BAD_NAME,
)

CURRENT = os.path.join(OUT, '20261202_10000.xlsx')
POOL = os.path.join(DATA, 'rg_contacts_backup.csv')
AUDIT = os.path.join(OUT, 'human_review3_removed_20261202.csv')
TARGET = 10000

#
#
#
V3_STRONG = re.compile(
    r'Fitness|Yoga|xx|xxx|Pilates|Dance|xx|xxx|xxx|xx|xx|xx|Muay Thai|'
    r'GREEN@|green@|xx|xxx|xxx|Sports Centre|Gymnasium|xx|xx|xx|xx|Estate|'
    r'xx|xx|xxx|Job Centre|Civic Centre|xx|Theatre|Cinemas|'
    r'xx|xx|Transportation|Employment Agency|xx|xx|Now TV|'
    r'xx|xx|xx|xxx|xxx|xxx|'
    r'China Unicom|China Shipping|Maersk|Coca-Cola|Kraft Foods|Mead Johnson|'
    r'Gas Company|PCCW|Tait \(Hk\)|Boaz|Promised Land|House Of Grace|Dickson Yoga',
    re.I,
)


#
V3_KEEP_EXACT = {
    'u-banquet (lee theatre plaza)',
    'the sky bar ( lee theatre plaza)',
    'san xi lou (lee theatre)',
    'bimdance limited',
    'inversion fitness equipment and supplies',
    'xxxxx',
    '23theatrexxxxxx - xxxxxxx',
    'xxxxxxltdcompany xxxxxx xx',
    'xxxxxx',
}


def v3_residual(name):
    n = norm(name)
    if n in V3_KEEP_EXACT:
        return None
    return 'xxxxxxx' if V3_STRONG.search(n) else None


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

#
    idx = {}
    for ln, kw in V3_REMOVE:
        idx.setdefault(ln, []).append(kw)
    removed, removed_clash, kept = [], [], []
    for i, r in enumerate(rows, 1):
        if i in idx:
            nm = norm(r.get('companyxx', ''))
            bad_kw = [kw for kw in idx[i] if kw.lower() not in nm]
            if bad_kw:
                print('[xxxxxx] x%dx xx=%s xxxxx=%s' % (i, nm, bad_kw))
                sys.exit(4)
            why = 'xxxxxxx / ' + '/'.join(idx[i])
            removed.append((i, r, why))
        elif phone8(r.get('phone', '')) in hist:
            removed_clash.append((i, r, 'xxxxxxx'))
        else:
            kept.append(r)
    print('xx %d (xxxxx) + %d (xxxx) | xx %d' % (
        len(removed), len(removed_clash), len(kept)))
    for i, r, why in removed[:15]:
        print('  x %d | %s | %s' % (i, norm(r.get('companyxx', '')), why))
    if len(removed) > 15:
        print('  ... xx %d xxxx' % (len(removed) - 15))

    need = TARGET - len(kept)
    print('xx %d x' % need)

    sup = build_suppression()
    seen_p = {phone8(r.get('phone', '')) for r in kept}
    seen_n = {company_key(r.get('companyxx', '')) for r in kept
              if len(company_key(r.get('companyxx', ''))) >= 3}
    bad_p = {phone8(r.get('phone', '')) for _, r, _ in removed + removed_clash}
    bad_n = {norm(r.get('companyxx', '')) for _, r, _ in removed + removed_clash}

#
#
    # xxxxxdatax，xxxx v3_residual + sensitive_hit + classify + xxxxxxxx。
    EXT_CAT = SAFE_CAT | {'xxxx', 'xxxx', 'xxxx', 'xxxx'}
    pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
    cand = [r for r in pool
            if (r.get('datasource') or '').strip() in CLEAN_SRC
            and (r.get('xx') or '').strip() in EXT_CAT
            and not BAD_NAME.search(r.get('companyxx', ''))
            and not v3_residual(r.get('companyxx', ''))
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
    for r in (added if args.show_all else added[:8]):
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
            bad['xxxxxxx'] += 1
            continue
        if v3_residual(r.get('companyxx', '')):
            bad['xxxxxxx'] += 1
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
    stamp = '20261202_10000_pre_human3'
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
    print('xxxx -> human_review3_removed_20261202.csv (%d x)' % (
        len(removed) + len(removed_clash)))


if __name__ == '__main__':
    main()
