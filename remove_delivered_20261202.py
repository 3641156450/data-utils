# -*- coding: utf-8 -*-
"""
x 20261202_10000 xxxxxnumberxxxxxx, xxxxxxxxxx。

xxxx(xxxxx): xxx -> xxxx+xxxx -> xx -> xxxxx。
xx: xxxxxxx(numberxxxxxx), xxxxxxxxxx。

xx:
    python -X utf8 remove_delivered_20261202.py
"""
import csv
import os
import re
import shutil
import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
DATA = os.path.join(BASE, 'data')
DELIV = os.path.join(ROOT, '20261202_10000.csv')
POOL = os.path.join(DATA, 'rg_contacts_backup.csv')
HIST = os.path.join(DATA, 'delivered_history.txt')
FIELDS = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']


def phone8(s):
    d = re.sub(r'\D', '', str(s or ''))
    return d[-8:] if len(d) >= 8 else ''


def main():
#
    with open(DELIV, encoding='utf-8-sig') as f:
        dset = set(phone8(r['phone']) for r in csv.DictReader(f))
    dset.discard('')
    print(f'[x] xxxnumberx8xx {len(dset)} x')

#
    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    bak = os.path.join(BASE, 'backup', f'rg_contacts_backup_pre_remove_{ts}.csv')
    os.makedirs(os.path.dirname(bak), exist_ok=True)
    shutil.copy2(POOL, bak)
    print(f'[xx] {bak}')

#
    with open(POOL, encoding='utf-8-sig', newline='') as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames or FIELDS
        rows = list(rd)
    kept = [r for r in rows if phone8(r.get('phone', '')) not in dset]
    removed = len(rows) - len(kept)
    print(f'[x] xxx {len(rows)} -> {len(kept)} (x {removed})')

#
    tmp = POOL + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=fields)
        wr.writeheader()
        wr.writerows(kept)
    os.replace(tmp, POOL)
    print(f'[x] xxxxxx -> {POOL}')

#
    with open(POOL, encoding='utf-8-sig') as f:
        pset = set(phone8(r.get('phone', '')) for r in csv.DictReader(f))
    inter = dset & pset
    print(f'[xx] xxxxxxxxx: {len(inter)}')
    if inter:
        raise SystemExit('xxxx: xxxxxxx, xxx!')

#
    if os.path.exists(HIST):
        hist = set(x.strip() for x in open(HIST, encoding='utf-8') if x.strip())
    else:
        hist = set()
    before = len(hist)
    hist |= dset
    added = len(hist) - before
    tmp_h = HIST + '.tmp'
    with open(tmp_h, 'w', encoding='utf-8') as f:
        f.write('\n'.join(sorted(hist)) + '\n')
    os.replace(tmp_h, HIST)
    print(f'[xxx] {before} -> {len(hist)} (xxxx {added}, xxxxxxxxxxx)')

    print('[xx] xxxxxxxxxxxxxxx, xxxxx。')


if __name__ == '__main__':
    main()
