# -*- coding: utf-8 -*-
"""x data/mall_records.jsonl x newtownplaza xxxxxfilterxx。

xx: python ingest_ntp_20261128.py
"""
import csv
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import ban_rules  # noqa: E402
from daily_grow_backup import phone8  # noqa: E402
from reclean_deliver_20261126 import bad_quality  # noqa: E402

MALL = os.path.join(BASE, 'data', 'mall_records.jsonl')
POOL = os.path.join(BASE, 'data', 'rg_contacts_backup.csv')
MAIN = os.path.join(BASE, 'data', 'rg_contacts_main10000.csv')
SRC_TAG = 'RG xxxxxx'

CAT_MAP = {
    'ladies fashion': 'xxxx', 'men fashion': 'xxxx',
    'sportswear and equipment': 'xxxx', 'kids wear': 'xxxx',
    'leather goods shoes bags': 'xxxx',
    'beauty and healthcare': 'xxxx',
    'audio visual electrical appliances': 'xxxx',
    'supermarket': 'xxxx', 'confectionary': 'xxxx',
    'deli and confectionery': 'xxxx',
    'jewellery watches': 'xxxx', 'jewellery': 'xxxx',
    'books stationery gifts': 'xxxx', 'home leisure': 'xxxx',
    'restaurants': 'xxxx', 'cafe': 'xxxx',
}


def main():
    used_p = set()
    for path in (POOL, MAIN):
        for r in csv.DictReader(open(path, encoding='utf-8-sig')):
            p = phone8(r.get('phone', ''))
            if p:
                used_p.add(p)
#
    added = 0
    mine = dup = 0
    with open(POOL, 'a', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['companyxx', 'phone', 'numberxx', 'email',
                                          'datasource', 'xsourcexx', 'xx'])
        for line in open(MALL, encoding='utf-8'):
            r = json.loads(line) if (json := __import__('json')) else None
            if 'newtownplaza' not in r.get('key', ''):
                continue
            p = phone8(r['phone'])
            if not p or len(p) != 8:
                continue
            if bad_quality({'companyxx': r['name'], 'phone': r['phone'], 'email': ''}):
                continue
            if ban_rules.is_mine(r['name'], '', r.get('url', ''), r.get('cat', '')):
                mine += 1
                continue
            if p in used_p:
                dup += 1
                continue
            used_p.add(p)
            cat = CAT_MAP.get(r.get('cat', ''), 'xxxx')
            tel = f'+852 {p}'
            tel_type = 'xx' if p[0] in '23' else 'xx'
            w.writerow({'companyxx': r['name'], 'phone': tel, 'numberxx': tel_type,
                        'email': '', 'datasource': SRC_TAG,
                        'xsourcexx': r.get('url', ''), 'xx': cat})
            added += 1
    print(f'[xx] xx {added} | xxx {mine} | xxx {dup}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
