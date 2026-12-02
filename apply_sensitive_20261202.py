# -*- coding: utf-8 -*-
"""xxxxxxxxxxxxxxx + xxxxxx 10000 + xxxx + xxxx.

xx:
  1 x 20261202_10000.xlsx (xxxxx)
  2 xxxxxxx(sensitive_hit) + xxx(ban_rules) -> xxxxx
  3 xxxxxxxxxxx(xxxxxx/xxx/xx/x)
  4 xxxxxxx(xxx+xx+phoneE164+xxx+xxx+xxxxx)
  5 xxxxxxxxx 20261202_10000.xlsx/.csv (xxxxx backup/)
xx: python -X utf8 apply_sensitive_20261202.py [--dry-run]
"""
import argparse, csv, os, re, sys
from collections import Counter
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import ban_rules, boss_rules
from rescreen_delivery_20261202 import read_xlsx, classify, company_key, write_xlsx
from suppression_filter import build_suppression, phone8, load_known_sources, DATA
from phone_e164 import phone_status
from sensitive_filter import sensitive_hit

OUT_DIR = os.path.abspath(os.path.join(BASE, '..'))
CURRENT = os.path.join(OUT_DIR, '20261202_10000.xlsx')
POOL = os.path.join(BASE, 'xxxx_20261202.csv')
KNOWN_SRC = os.path.join(DATA, 'rg_contacts_deliver_60000.csv')
TARGET = 10000
PHONE_RE = re.compile(r'^[+]?[0-9()\-\s]{7,20}$')
MAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def full_check(row, seen_p, seen_n, sup):
    """xxxx: xxx + xx + phone/email + xxx + xxxx. xx None x (xx,x)."""
    name, phone, mail = row.get('companyxx', ''), row.get('phone', ''), row.get('email', '')
    link, cat = row.get('xsourcexx', ''), row.get('xx', '')
#
    why = sensitive_hit(name, cat)
    if why:
        return ('xxxxx', why)
    # xxxxx(xx rescreen.classify x R1/R2/R3)
    hit = classify(row, seen_p, seen_n, sup)
    if hit:
        return hit
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true', help='xxxxxx')
    ap.add_argument('--pool', default=POOL)
    args = ap.parse_args()

    ok, issues = boss_rules.audit()
    if not ok:
        print('[xxxxxx]', issues); sys.exit(3)
    print('[xxxx] xx')

    head, rows = read_xlsx(CURRENT)
    print(f'xxxxxx: {len(rows)} x | xx {head}')

    sup = build_suppression()
    known_src = load_known_sources(KNOWN_SRC)

    # ---- 1 xx ----
    kept, removed = [], []
    reason_cnt = Counter()
    for r in rows:
        why = sensitive_hit(r.get('companyxx', ''), r.get('xx', ''))
        if why:
            removed.append((r, why))
            reason_cnt[why.split('[')[0]] += 1
        else:
            kept.append(r)
    print(f'\n===== xxxx =====')
    for k, n in reason_cnt.most_common():
        print(f'  {n:5} {k}')
    print(f'xx {len(removed)} | xx {len(kept)}')

    need = TARGET - len(kept)
    print(f'\nxx {need} x')

    added = []
    if need > 0:
        pool = list(csv.DictReader(open(args.pool, encoding='utf-8-sig')))
        print(f'xxx {len(pool)} x')
        seen_p = {phone8(r.get('phone', '')) for r in kept}
        seen_n = {company_key(r.get('companyxx', '')) for r in kept
                  if len(company_key(r.get('companyxx', ''))) >= 3}
#
        cand = [r for r in pool if phone8(r.get('phone', '')) not in seen_p]
        cand.sort(key=lambda r: (r.get('datasource', '').strip() not in known_src))
        for r in cand:
            if len(added) >= need:
                break
            if full_check(r, seen_p, seen_n, sup):
                continue
            added.append(r)
            seen_p.add(phone8(r.get('phone', '')))
            k = company_key(r.get('companyxx', ''))
            if k and len(k) >= 3:
                seen_n.add(k)
        print(f'xx {len(added)} x | sourcexx {dict(Counter((r.get("datasource") or "").strip() for r in added))}')

    final = kept + added
    print(f'\nxx {len(final)} x')

    # ---- 4 xxxx ----
    print('\n===== xxxx =====')
    chk_p, chk_n = set(), set()
    bad = Counter()
    for r in final:
        hit = full_check(r, chk_p, chk_n, sup)
        if hit:
            bad[hit[0]] += 1
            continue
        chk_p.add(phone8(r.get('phone', '')))
        k = company_key(r.get('companyxx', ''))
        if k and len(k) >= 3:
            chk_n.add(k)
    print(f'xx {sum(bad.values())} {dict(bad)}')
    phones = [phone8(r.get('phone', '')) for r in final]
    print(f'xxphone {len(set(phones))}/{len(phones)} | xx {sum(1 for p in phones if not p)}')
    delivered = set()
    for line in open(os.path.join(DATA, 'delivered_history.txt'), encoding='utf-8'):
        d = phone8(line)
        if d:
            delivered.add(d)
    clash = sum(1 for p in phones if p in delivered)
    print(f'xxxxxx {clash}')
    src = Counter((r.get('datasource') or '').strip() for r in final)
    n_new = sum(v for k, v in src.items() if k not in known_src)
    print(f'sourcexx: xsource {n_new} / xsource {len(final)-n_new}')

    if bad or clash or len(set(phones)) != len(phones) or len(final) != TARGET:
        print('\n[xxxx] xxx'); sys.exit(2)

    if args.dry_run:
        print('\n[dry-run] xxx'); return

    # ---- 5 xxxx ----
    csv_path = os.path.join(OUT_DIR, f'{TARGET}_sensitive.csv')
    xlsx_path = os.path.join(OUT_DIR, f'{TARGET}_sensitive.xlsx')
    tmp = csv_path + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=head, extrasaction='ignore')
        w.writeheader()
        w.writerows(final)
    os.replace(tmp, csv_path)
    write_xlsx(xlsx_path, head, final)
#
    for src_p, dst_p in ((csv_path, os.path.join(OUT_DIR, f'20261202_{TARGET}.csv')),
                         (xlsx_path, os.path.join(OUT_DIR, f'20261202_{TARGET}.xlsx'))):
        t = dst_p + '.new'
        with open(src_p, 'rb') as fi, open(t, 'wb') as fo:
            fo.write(fi.read())
        os.replace(t, dst_p)
#
    os.remove(csv_path); os.remove(xlsx_path)
    print(f'\nxxxx -> {os.path.join(OUT_DIR, f"20261202_{TARGET}.csv")}')
    print(f'xxxx -> {os.path.join(OUT_DIR, f"20261202_{TARGET}.xlsx")}')

#
    audit = os.path.join(OUT_DIR, 'sensitive_removed_20261202.csv')
    t = audit + '.tmp'
    with open(t, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['companyxx','phone','xxxx'])
        for r, why in removed:
            w.writerow([r.get('companyxx',''), r.get('phone',''), why])
    os.replace(t, audit)
    print(f'xxxx -> {audit} ({len(removed)} x)')


if __name__ == '__main__':
    main()
