# -*- coding: utf-8 -*-
r"""xxxxxxxxxxxxxxx：xxxxx 86 xxx/xxxx/xxxx
xxxxx + xxsourcexx 10000 + xxxx + xxxxxx。

x _final_read_hits.csv xxxxx，xx _final_read_keep.py xxxxx，
xcompanyx norm xxxx（xxxxxxxx）。

xx：
  python -X utf8 apply_final_read_20261202.py --dry-run [--show-all]
  python -X utf8 apply_final_read_20261202.py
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
from _v4_remove_list import hit_reason as v4_hit
from _v5_remove_list import hit_reason as v5_hit
from _v6_remove_list import hit_reason as v6_hit
from _v6_add_whitelist import V6_REAL_ADD
from _final_read_keep import KEEP_SET
from _final_read_diag import hit as brand_hit
from all_removed import all_removed_names
from apply_human_review3_20261202 import v3_residual
from _v3_added_bad import is_added_bad
from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history
from apply_v4_unicode_fix import BLOCK_24

CURRENT = os.path.join(OUT, '20261202_10000.xlsx')
POOL = os.path.join(DATA, 'rg_contacts_backup.csv')
#
HITS = os.environ.get('FR2_HITS', os.path.join(OUT, '_final_read_hits.csv'))
AUDIT = os.environ.get('FR2_AUDIT', os.path.join(OUT, 'final_read_removed_20261202.csv'))
ADD_WHITELIST_FILE = os.environ.get('FR2_WHITELIST', os.path.join(BASE, '_final_read_add_whitelist.py'))
STAMP = os.environ.get('FR2_STAMP', '20261202_10000_pre_final_read')
TARGET = 10000


def load_add_whitelist():
    """xxxxxxxxxxxxxxx；xxxxxxxxxxxx。"""
    if not os.path.exists(ADD_WHITELIST_FILE):
        return set()
    import importlib.util
    spec = importlib.util.spec_from_file_location('_fr_add_wl', ADD_WHITELIST_FILE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return {norm(x) for x in getattr(m, 'ADD_NAMES', [])}

SOFT_CAT = {'xxxx', 'xxxx', 'xxxx', 'xxxx'}
SOFT_ALLOW = __import__('re').compile(
    r'beaut|salon|nail|hair|skin|cosmet|parlour|spa\b|tan\b|\bfacial\b|'
    r'massage|xx|xx|xx|xx|xx|xx|xx|xx|'
    r'xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx'
)
NON_IND = __import__('re').compile(
    r'slimming|derma|clinic|medical|medx|medsci|'
    r'oral|maxillofacial|\bsurg\b|\bdr\b|dentist|xx|xx|xx',
    __import__('re').I,
)
PRO_BLOCK = __import__('re').compile(
    r'certified public|acctnts|accountants?|\bc\s*p\s*a\b|auditor|taxation|'
    r'bookkeep|consultants?|\bexecutive\b|\bmgt\b|& associates|&\s*(?:co|company)\b',
    __import__('re').I,
)
BLOCK_NAME = {'châteraisé', 'xxxxxx', 'algorithmic trading group atg',
              'international administrators ltd', 'cheng kwok leung',
              'fok eric c k', 'chow chun yin', 'cheng yu cheung',
              'bouveron eric pierre'}


def all_hit(name):
    if bad_reason(name):
        return 'xxxxxxx'
    if v3_residual(name):
        return 'xxxxxxx'
    if is_added_bad(name):
        return 'xxxxxx'
    for fn, tag in ((v4_hit, 'xxxxxxx'), (v5_hit, 'xxxxxxx'),
                    (v6_hit, 'xxxxxxx')):
        w = fn(name)
        if w:
            return tag + ':' + w[0]
    return None


def soft_cat_ok(r):
    cat = (r.get('xx') or '').strip()
    if cat in SOFT_CAT:
        n = norm(r.get('companyxx', ''))
        return n in V6_REAL_ADD or bool(SOFT_ALLOW.search(n))
    return True


def load_final_mines():
    """xxxxx，xxxxxxx，xx {normx: xxxx}。"""
    mines = {}
    with open(HITS, encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            nm = r.get('companyx', '')
            n = norm(nm)
            if n in KEEP_SET:
                continue
            mines[n] = r.get('xxxx', 'xxxx')
    return mines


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

    mines = load_final_mines()
    print('xxxxxxx %d x（xxxxx %d xxxx）' % (len(mines), len(KEEP_SET)))

    head, rows = read_xlsx(CURRENT)
    print('xxxxx %d x' % len(rows))

#
    kept, removed = [], []
    for i, r in enumerate(rows, 1):
        nm = norm(r.get('companyxx', ''))
        if nm in mines:
            removed.append((i, r, mines[nm]))
            continue
        kept.append(r)
    print('xxxx %d | xx %d' % (len(removed), len(kept)))
    for i, r, why in removed:
        print('  x %5d | %s | %s | %s' % (
            i, norm(r.get('companyxx', '')), r.get('phone', ''), why))

    need = TARGET - len(kept)
    print('xx %d x' % need)

    hist = load_history()
    removed_names = all_removed_names() | {norm(x) for x in BLOCK_24} | set(mines.keys())
    sup = build_suppression()
    seen_p = {phone8(r.get('phone', '')) for r in kept}
    seen_n = {company_key(r.get('companyxx', '')) for r in kept
              if len(company_key(r.get('companyxx', ''))) >= 3}
    bad_p = {phone8(r.get('phone', '')) for _, r, _ in removed}

#
    add_whitelist = load_add_whitelist()

    EXT_SRC = set(CLEAN_SRC) | {'SiteC Maps xxPOI'}  # xxxxxxx SiteC 4623 x，xxsource
    EXT_CAT = {'mfg', 'mfgxx', 'xx', 'xxxx', 'xxxx',
               'xxxx', 'xxxx', 'xxxx', 'xxxx', 'xxxx',
               'xxxx', 'xxxx', 'xxxx', 'xxxx', 'xxxx'}
    GOOD_CAT = {'mfg', 'mfgxx', 'xx', 'xxxx', 'xxxx',
                'xxxx', 'xxxx', 'xxxx', 'xxxx', 'xxxx'}
    pool = []
    for pf in (POOL,
               os.path.join(OUT, 'xxxx_10000_20261202.csv'),
               os.path.join(OUT, 'xxxx_newsource_20261202.csv')):
        if os.path.exists(pf):
            pool.extend(csv.DictReader(open(pf, encoding='utf-8-sig')))
    cand = [r for r in pool
            if (r.get('datasource') or '').strip() in EXT_SRC
            and (r.get('xx') or '').strip() in EXT_CAT
            and not BAD_NAME.search(norm(r.get('companyxx', '')))
            and not PRO_BLOCK.search(norm(r.get('companyxx', '')))
            and not NON_IND.search(norm(r.get('companyxx', '')))
            and soft_cat_ok(r)
            and norm(r.get('companyxx', '')) not in BLOCK_NAME
            and not all_hit(r.get('companyxx', ''))
            and not brand_hit(r.get('companyxx', ''))
            and norm(r.get('companyxx', '')) not in removed_names
            and phone8(r.get('phone', '')) not in seen_p
            and phone8(r.get('phone', '')) not in hist
            and phone8(r.get('phone', '')) not in bad_p
            and (not add_whitelist or norm(r.get('companyxx', '')) in add_whitelist)]
    def prio(r):
        n = norm(r.get('companyxx', ''))
        if add_whitelist and n in add_whitelist:
            return 0
        if n in V6_REAL_ADD:
            return 1
        if (r.get('xx') or '').strip() in GOOD_CAT:
            return 2
        return 3
    cand.sort(key=prio)
    print('xxsourcexx(xfilter) %d x | xxxxx>xxxxx>xxxx xx' % len(cand))

    added, skip_cnt = [], Counter()
    for r in cand:
        if len(added) >= need:
            break
        name = norm(r.get('companyxx', ''))
        if PRO_BLOCK.search(name):
            skip_cnt['xxxxxx'] += 1
            continue
        if NON_IND.search(name):
            skip_cnt['xxmedscixx'] += 1
            continue
        if not soft_cat_ok(r):
            skip_cnt['xxxxxxxxxx'] += 1
            continue
        if name in BLOCK_NAME or name in mines:
            skip_cnt['xxxxx/xxxx'] += 1
            continue
        w = all_hit(name)
        if w:
            skip_cnt[w.split(':')[0]] += 1
            continue
        if name in removed_names:
            skip_cnt['xxxxx'] += 1
            continue
        if sensitive_hit(name, r.get('xx', '')):
            skip_cnt['xx'] += 1
            continue
        hit = classify(r, seen_p, seen_n, sup)
        if hit:
            skip_cnt['xxx'] += 1
            continue
        r = dict(r)
        added.append(r)
        seen_p.add(phone8(r.get('phone', '')))
        k = company_key(name)
        if k and len(k) >= 3:
            seen_n.add(k)
    print('xx %d | xx %s' % (len(added), dict(skip_cnt)))
    print('xxsourcexx %s' % dict(Counter((r.get('datasource') or '').strip() for r in added)))
    print('xxxx%s:' % ('(xx)' if args.show_all else '(x30)'))
    for r in (added if args.show_all else added[:30]):
        print('  %s | %s | %s' % ((r.get('xx') or '').strip(),
                                  norm(r.get('companyxx', '')), (r.get('phone') or '').strip()))

    final = kept + added
    if len(added) < need:
        print('[xxxx] x %d x, xxx' % (need - len(added)))
        sys.exit(2)

#
    print('\n===== xxxx =====')
    cp, cn, bad = set(), set(), Counter()
    for r in final:
        nm = r.get('companyxx', '')
        if '\\u' in nm:
            bad['unicodexxxx'] += 1
            continue
        if all_hit(nm):
            bad['xxxxxx'] += 1
            continue
        if norm(nm) in removed_names:
            bad['xxxxxxx'] += 1
            continue
        if sensitive_hit(nm, r.get('xx', '')):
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
    stamp = STAMP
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

    t = AUDIT + '.tmp'
    with open(t, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['xxx', 'companyxx', 'phone', 'xxxx', 'xsourcexx'])
        for i, r, why in removed:
            w.writerow([i, norm(r.get('companyxx', '')), r.get('phone', ''),
                        why, r.get('xsourcexx', '')])
    os.replace(t, AUDIT)
    print('\nxxxx -> 20261202_10000.xlsx/.csv')
    print('xx -> final_read_removed_20261202.csv (%d x)' % len(removed))


if __name__ == '__main__':
    main()
