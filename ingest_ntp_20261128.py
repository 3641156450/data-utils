# -*- coding: utf-8 -*-
"""把 data/mall_records.jsonl 中 newtownplaza 净新记录过筛入池。

运行: python ingest_ntp_20261128.py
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
POOL = os.path.join(BASE, 'data', 'hk_contacts_backup.csv')
MAIN = os.path.join(BASE, 'data', 'hk_contacts_main10000.csv')
SRC_TAG = 'HK 商场店铺目录'

CAT_MAP = {
    'ladies fashion': '服装纺织', 'men fashion': '服装纺织',
    'sportswear and equipment': '服装纺织', 'kids wear': '服装纺织',
    'leather goods shoes bags': '服装纺织',
    'beauty and healthcare': '美容美发',
    'audio visual electrical appliances': '电子机电',
    'supermarket': '商贸服务', 'confectionary': '餐饮食品',
    'deli and confectionery': '餐饮食品',
    'jewellery watches': '珠宝首饰', 'jewellery': '珠宝首饰',
    'books stationery gifts': '设计服务', 'home leisure': '商贸服务',
    'restaurants': '餐饮食品', 'cafe': '餐饮食品',
}


def main():
    used_p = set()
    for path in (POOL, MAIN):
        for r in csv.DictReader(open(path, encoding='utf-8-sig')):
            p = phone8(r.get('電話', ''))
            if p:
                used_p.add(p)
    # jsonl 里 newtownplaza 已入池的去重: 记录追加后 key 无法回查, 用电话判
    added = 0
    mine = dup = 0
    with open(POOL, 'a', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['公司名稱', '電話', '號碼類型', '郵箱',
                                          '數據源', '來源鏈接', '類別'])
        for line in open(MALL, encoding='utf-8'):
            r = json.loads(line) if (json := __import__('json')) else None
            if 'newtownplaza' not in r.get('key', ''):
                continue
            p = phone8(r['phone'])
            if not p or len(p) != 8:
                continue
            if bad_quality({'公司名稱': r['name'], '電話': r['phone'], '郵箱': ''}):
                continue
            if ban_rules.is_mine(r['name'], '', r.get('url', ''), r.get('cat', '')):
                mine += 1
                continue
            if p in used_p:
                dup += 1
                continue
            used_p.add(p)
            cat = CAT_MAP.get(r.get('cat', ''), '商贸服务')
            tel = f'+852 {p}'
            tel_type = '固话' if p[0] in '23' else '手机'
            w.writerow({'公司名稱': r['name'], '電話': tel, '號碼類型': tel_type,
                        '郵箱': '', '數據源': SRC_TAG,
                        '來源鏈接': r.get('url', ''), '類別': cat})
            added += 1
    print(f'[入池] 新增 {added} | 扫雷剔 {mine} | 撞号剔 {dup}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
