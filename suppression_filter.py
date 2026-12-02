# -*- coding: utf-8 -*-
"""xxxxxx(xx suppression list xxxx): xxxxx"xxx/xxxx"number。

xx(xxxx 2026 xxxx):
  - suppression list xxxxxx, xxxxxxxxx, xxxxxxxxxx
  - xxxxsource: ①xxxxxx(data/delivered_history.txt) ②xxxxxxxx(xx --client-file)
  - companyxxxxxxxxxx: xxemail 62% x gmail/yahoo xxx, xsourcexxxx 4 xxxx,
    xxxxcompanyxx, xxxxxxxx (xxx 2026-12-01)

xx:
  python -X utf8 suppression_filter.py --input data/rg_contacts_backup.csv --out data/clean_increment.csv
  python -X utf8 suppression_filter.py --input pool.csv --out clean.csv \
      --client-file xxxxxxx.csv --max 10000
  # xxxx: from suppression_filter import build_suppression, filter_rows
"""
import argparse
import csv
import hashlib
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
HISTORY = os.path.join(DATA, 'delivered_history.txt')
FIELDS = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']


def phone8(s):
    d = re.sub(r'\D', '', str(s or ''))
    return d[-8:] if len(d) >= 8 else ''


def namekey(s):
    """companyxxxx: xxx/xx/xxx, xxxxxx。
    supervisorxxx 2 x: xxcompanyxnumber/xxxxx 1 x -> xxxxx。"""
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', (s or '').lower())


def hash_phone(p, algo='sha256', salt='', fmt='digits8'):
    """xxxxxxphone8xxx(clean-room xxxxx)。

    fmt: digits8=x8x(xx) / prefix852=852xx / raw=xx(xxxxxx)
    """
    if fmt == 'prefix852':
        norm = '852' + p
    elif fmt == 'raw':
        norm = p
    else:
        norm = p
    try:
        return hashlib.new(algo, (salt + norm).encode('utf-8')).hexdigest()
    except ValueError:
        raise ValueError(f'xxxxxxxx: {algo} (x sha256/md5/sha1)')


class Suppression:
    """xxx: xxx + xxxxxx(clean-room, xxxxxxx)。

    `p in suppression` xxxxxx; len() xxxxxx。
    """
    def __init__(self, phones=(), hashes=(), algo='sha256', salt='', fmt='digits8'):
        self.phones = set(phones)
        self.hashes = set(h.lower() for h in hashes)
        self.algo, self.salt, self.fmt = algo, salt, fmt

    def __contains__(self, p):
        if p in self.phones:
            return True
        if self.hashes:
            return hash_phone(p, self.algo, self.salt, self.fmt) in self.hashes
        return False

    def __len__(self):
        return len(self.phones) + len(self.hashes)


def build_suppression(history_path=HISTORY, client_files=(), hash_files=(),
                      hash_algo='sha256', hash_salt='', hash_fmt='digits8'):
    """xxxxxx + xxxxx + xxxxx -> Suppression xx"""
    phones = set()
    for path in [history_path] + list(client_files):
        if not path or not os.path.exists(path):
            continue
        with open(path, encoding='utf-8-sig', errors='ignore') as f:
            if path.lower().endswith(('.csv', '.tsv')):
                for row in csv.DictReader(f):
                    for key in ('phone', 'phone', 'Phone', 'phone', 'tel', 'Tel'):
                        if key in row:
                            p = phone8(row[key])
                            if p:
                                phones.add(p)
                            break
            else:
                for line in f:
                    p = phone8(line)
                    if p:
                        phones.add(p)
    hashes = set()
    for path in hash_files:
        if not path or not os.path.exists(path):
            continue
        with open(path, encoding='utf-8', errors='ignore') as f:
            for line in f:
                h = line.strip().lower()
#
                h = re.split(r'[,:\t]', h)[0].strip()
                if re.fullmatch(r'[0-9a-f]{32,64}', h):
                    hashes.add(h)
    return Suppression(phones, hashes, hash_algo, hash_salt, hash_fmt)


def filter_rows(rows, suppression, max_rows=None, log=None, dedup_company=True,
                require_new_source=False, known_sources=()):
    """xxxxxx; xx (xxx, xxx)。

    xxxx(supervisorxx x2x/x7x):
      1. xxx: xxxx/xxxxx(phonex8x) -> x
      2. phonexxxx: xxxx -> x
      3. companyxxxx(dedup_company=True): xxxxx 1 x, xxxxxx 1 x -> x
    xsourcexx(require_new_source=True): datasourcexx known_sources(xxxxxxsource) -> x,
      xxxxxxxxxxxxxdatasource(supervisorxxx7x)。
    """
    kept, dropped = [], 0
    drop_dup_phone = drop_dup_company = drop_old_source = 0
    seen_phone, seen_name = set(), set()
    known = set(known_sources)
    for row in rows:
        p = phone8(row.get('phone', ''))
        if not p or p in suppression or p in seen_phone:
            dropped += 1
            drop_dup_phone += 1
            continue
        nk = namekey(row.get('companyxx', ''))
        if dedup_company and nk and nk in seen_name:
            dropped += 1
            drop_dup_company += 1
            continue
        src = (row.get('datasource') or '').strip()
        if require_new_source and known and src in known:
            dropped += 1
            drop_old_source += 1
            continue
        seen_phone.add(p)
        if nk:
            seen_name.add(nk)
        kept.append(row)
        if max_rows and len(kept) >= max_rows:
            break
    if log:
        log(f'[xxx] xx {len(rows)} x -> x {dropped} '
            f'(xxx/xxx+xx {drop_dup_phone} / xxxx {drop_dup_company} / xsource {drop_old_source}) -> x {len(kept)}')
    return kept, dropped


def load_known_sources(path):
    """xxxx CSV xx「xxxxxdatasource」xx(supervisorxxx7x: xxdatasource)。"""
    if not path or not os.path.exists(path):
        return set()
    with open(path, encoding='utf-8-sig', errors='ignore') as f:
        return set((r.get('datasource') or '').strip() for r in csv.DictReader(f)
                   if (r.get('datasource') or '').strip())


def main():
    ap = argparse.ArgumentParser(description='xxxxxxxx(xxxx/xxxxx + xxxx + xsource)')
    ap.add_argument('--input', required=True, help='xxx CSV(xxxxxxx)')
    ap.add_argument('--out', required=True, help='xxxx CSV')
    ap.add_argument('--client-file', action='append', default=[], help='xxxxx CSV(xxx), phonexx phone/Phone/tel')
    ap.add_argument('--client-hash', action='append', default=[], help='xxxxx(xxx), xxxxx; xxxx sha256/md5 xx')
    ap.add_argument('--hash-algo', default='sha256', choices=['sha256', 'md5', 'sha1'], help='xxxxxx, xx sha256')
    ap.add_argument('--hash-salt', default='', help='xxxxxx(xxxx)')
    ap.add_argument('--hash-fmt', default='digits8', choices=['digits8', 'prefix852', 'raw'], help='xxxxxnumberxxx, xx digits8')
    ap.add_argument('--history', default=HISTORY, help='xxxxxx txt, xx data/delivered_history.txt')
    ap.add_argument('--max', type=int, default=0, help='xxxxxx, 0=xx')
    ap.add_argument('--no-dedup-company', action='store_true', help='xxxxxxxx(xxx: xcompanyxx/xxxx1x)')
    ap.add_argument('--require-new-source', action='store_true', help='xxxxxxxxxdatasource(xsourcexsourcexx)')
    ap.add_argument('--known-source-file', default=os.path.join(DATA, 'rg_contacts_deliver_60000.csv'),
                    help='xxxsourcexxxsource CSV, xx data/rg_contacts_deliver_60000.csv')
    args = ap.parse_args()

    sup = build_suppression(args.history, args.client_file, args.client_hash,
                            args.hash_algo, args.hash_salt, args.hash_fmt)
    known = load_known_sources(args.known_source_file) if args.require_new_source else ()
    if args.require_new_source:
        print(f'[xsourcexx] xxxxxxsource {len(known)} x: {sorted(known)}')
    with open(args.input, encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    kept, dropped = filter_rows(rows, sup, args.max or None,
                                log=lambda s: print(s),
                                dedup_company=not args.no_dedup_company,
                                require_new_source=args.require_new_source,
                                known_sources=known)
#
    from collections import Counter
    src_counts = Counter((r.get('datasource') or '').strip() or '(x)' for r in kept)
    print('[sourcexx] xxxdatasourcexx:')
    for src, n in src_counts.most_common():
        tag = 'xsource(xxx)' if src in known else 'xsource'
        print(f'  {tag:12} {n:6}  {n/len(kept)*100 if kept else 0:5.1f}%  {src}')
    tmp = args.out + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys() if rows else FIELDS)
        w.writeheader()
        w.writerows(kept)
    os.replace(tmp, args.out)
    print(f'xx -> {args.out} ({len(kept)} x)')


if __name__ == '__main__':
    sys.exit(main())
