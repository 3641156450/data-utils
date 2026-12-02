# -*- coding: utf-8 -*-
"""
mine_sweep_r18.py — 备用池 HotFrog 官方分类尾段补扫(2026-11-20)

背景: 分类枚举轮(类别尾段禁项)当年只清了主表, 备用池从未被扫过。
本次用 ban_rules.BANNED_URL_CATS(9 个禁分类)扫备用池, 命中即删。
判定优先级已修正: 分类尾段检查 > KEEP 保护(商号不会自我归到禁分类)。

用法:
    python mine_sweep_r18.py            # 扫描并删除, 重写备用池 csv+xlsx
    python mine_sweep_r18.py --dry-run  # 只报告不删除
"""
import argparse
import csv
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

sys.path.insert(0, BASE)
import ban_rules  # noqa: E402


def write(rows, xp, cp):
    tmp = cp + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=HEAD)
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in HEAD})
    os.replace(tmp, cp)
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(HEAD)
    for r in rows:
        ws.append([r[k] for k in HEAD])
    wb.save(xp + '.tmp')
    os.replace(xp + '.tmp', xp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()

    path = os.path.join(DATA, 'hk_contacts_backup.csv')
    with open(path, encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    keep, dropped = [], []
    for r in rows:
        why = ban_rules._banned_cat(r.get('來源鏈接') or '')
        if why:
            dropped.append((r['公司名稱'][:44], r['電話'], why[1]))
        else:
            keep.append(r)
    print(f'扫描 {len(rows)} 条 | 命中禁分类 {len(dropped)} 条 | 保留 {len(keep)} 条')
    for nm, ph, cat in dropped:
        print(f'  删: {nm} | {ph} | 分类: {cat}')
    if dropped and not args.dry_run:
        write(keep, os.path.join(DATA, 'hk_contacts_backup.xlsx'), path)
        print(f'已重写备用池 csv+xlsx: {len(rows)} -> {len(keep)}')
    elif args.dry_run:
        print('[演练] dry-run, 未写文件')


if __name__ == '__main__':
    main()
