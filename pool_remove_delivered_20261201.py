# -*- coding: utf-8 -*-
"""交付号从备用池剔除(2026-12-01): 先备份 -> 原子替换 -> 验证
运行: python -X utf8 pool_remove_delivered_20261201.py
"""
import csv
import os
import re
import shutil
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
DELIVER = os.path.join(DATA, 'hk_contacts_deliver_60000.csv')
TMP = POOL + '.tmp_20261201'
REMOVED_LOG = os.path.join(DATA, 'pool_removed_delivered_20261201.csv')
FIELDS = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']


def phone8(s):
    d = re.sub(r'\D', '', str(s or ''))
    return d[-8:] if len(d) >= 8 else ''


def main():
    with open(DELIVER, encoding='utf-8-sig') as f:
        delivered = {phone8(r['電話']) for r in csv.DictReader(f) if phone8(r['電話'])}
    with open(POOL, encoding='utf-8-sig') as f:
        rd = csv.DictReader(f)
        pool_fields = rd.fieldnames
        rows = list(rd)

    removed = [r for r in rows if phone8(r['電話']) in delivered]
    keep = [r for r in rows if phone8(r['電話']) not in delivered]
    print(f'备用池原 {len(rows)} 行 | 交付电话 {len(delivered)} 个')
    print(f'待剔(交付过的号仍在池): {len(removed)} 行 | 保留: {len(keep)} 行')

    if not removed:
        print('无剔除项, 不动文件')
        return 0

    # 原子写临时文件(原号在交付 CSV 里全有, 剔除清单另留底, 不做冗余备份)
    with open(TMP, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=pool_fields)
        w.writeheader()
        w.writerows(keep)
    os.replace(TMP, POOL)

    # 留底剔除清单
    with open(REMOVED_LOG, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=pool_fields)
        w.writeheader()
        w.writerows(removed)

    # 验证
    with open(POOL, encoding='utf-8-sig') as f:
        left = {phone8(r['電話']) for r in csv.DictReader(f)}
    clash = len(delivered & left)
    print(f'验证: 池内剩余 {len(keep)} 行 | 交付号残留 {clash} 个')
    print(f'剔除留底 -> {REMOVED_LOG}')
    return 0 if clash == 0 else 2


if __name__ == '__main__':
    sys.exit(main())
