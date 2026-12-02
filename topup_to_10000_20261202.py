# -*- coding: utf-8 -*-
"""把已复筛的 9946 条补足到 10000: 从现网池按同口径取候选, 合并后全量终检.
输入: ../交付件_9946_已复筛_20261202.csv + data/hk_contacts_backup.csv
输出: ../交付件_10000_终检_20261202.csv / .xlsx (覆盖式新文件, 不动输入)
用法: python -X utf8 topup_to_10000_20261202.py [--target 10000]
"""
import argparse, csv, os, re, sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from rescreen_delivery_20261202 import classify, company_key
from suppression_filter import build_suppression, phone8, load_known_sources, DATA, FIELDS
from openpyxl import Workbook

POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
KNOWN_SRC = os.path.join(DATA, 'hk_contacts_deliver_60000.csv')
CUR = os.path.abspath(os.path.join(BASE, '..', '交付件_9946_已复筛_20261202.csv'))
OUT_DIR = os.path.abspath(os.path.join(BASE, '..'))


def write_xlsx(path, head, rows):
    wb = Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(head)
    for r in rows:
        ws.append([r.get(k, '') for k in head])
    ws.freeze_panes = 'A2'
    widths = {'公司名稱': 34, '電話': 16, '號碼類型': 12, '郵箱': 30,
              '數據源': 14, '來源鏈接': 46, '類別': 20}
    from openpyxl.utils import get_column_letter
    for i, k in enumerate(head, 1):
        ws.column_dimensions[get_column_letter(i)].width = widths.get(k, 16)
    wb.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--target', type=int, default=10000)
    ap.add_argument('--current', default=CUR)
    ap.add_argument('--pool', default=POOL)
    ap.add_argument('--out-dir', default=OUT_DIR)
    args = ap.parse_args()

    cur = list(csv.DictReader(open(args.current, encoding='utf-8-sig')))
    pool = list(csv.DictReader(open(args.pool, encoding='utf-8-sig')))
    head = list(cur[0].keys())
    need = args.target - len(cur)
    print(f'当前 {len(cur)} 条, 目标 {args.target}, 需补 {need} 条')

    sup = build_suppression()
    known = load_known_sources(KNOWN_SRC)

    # 以当前交付件初始化 seen 集合
    seen_p = {phone8(r.get('電話', '')) for r in cur}
    seen_n = {company_key(r.get('公司名稱', '')) for r in cur
              if len(company_key(r.get('公司名稱', ''))) >= 3}

    # 池内候选: 排除已在交付件的号; 新源优先(实际新源已采尽, 主要是老源新号)
    cand = [r for r in pool if phone8(r.get('電話', '')) not in seen_p]
    cand.sort(key=lambda r: (r.get('數據源', '').strip() not in known))

    added = []
    for r in cand:
        if len(added) >= need:
            break
        if classify(r, seen_p, seen_n, sup):
            continue
        added.append(r)
        seen_p.add(phone8(r.get('電話', '')))
        k = company_key(r.get('公司名稱', ''))
        if k and len(k) >= 3:
            seen_n.add(k)
    print(f'补入 {len(added)} 条: {dict(Counter((r.get("數據源") or "").strip() for r in added))}')

    final = cur + added

    # ===== 全量终检(对合并后的完整件重新过一遍所有口径) =====
    print('\n===== 合并后全量终检 =====')
    sup2 = build_suppression()
    chk_p, chk_n = set(), set()
    bad = Counter()
    for r in final:
        hit = classify(r, chk_p, chk_n, sup2)
        if hit:
            bad[hit[0]] += 1
            continue
        chk_p.add(phone8(r.get('電話', '')))
        k = company_key(r.get('公司名稱', ''))
        if k and len(k) >= 3:
            chk_n.add(k)
    print(f'终检总行 {len(final)} | 违规 {sum(bad.values())} {dict(bad)}')

    phones = [phone8(r.get('電話', '')) for r in final]
    print(f'唯一电话 {len(set(phones))}/{len(phones)} | 空号 {sum(1 for p in phones if not p)}')
    # 与已交付 6 万撞号
    delivered = set()
    for line in open(os.path.join(DATA, 'delivered_history.txt'), encoding='utf-8'):
        d = phone8(line)
        if d:
            delivered.add(d)
    print(f'与已交付6万撞号 {sum(1 for p in phones if p in delivered)}')

    src = Counter((r.get('數據源') or '').strip() for r in final)
    n_new = sum(v for k, v in src.items() if k not in known)
    print(f'源分布: 新源 {n_new} / 老源 {len(final)-n_new}')
    for k, v in src.most_common():
        print(f'  {"新源" if k not in known else "老源"} {v:6}  {k}')

    if bad or len(set(phones)) != len(phones) or len(final) != args.target:
        print('\n[终检未过] 不写盘')
        sys.exit(2)

    # 落盘(原子)
    base = f'交付件_{len(final)}_终检_20261202'
    csv_path = os.path.join(args.out_dir, base + '.csv')
    xlsx_path = os.path.join(args.out_dir, base + '.xlsx')
    tmp = csv_path + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=head)
        w.writeheader()
        w.writerows(final)
    os.replace(tmp, csv_path)
    write_xlsx(xlsx_path, head, final)
    print(f'\n写出 -> {csv_path}')
    print(f'写出 -> {xlsx_path}')


if __name__ == '__main__':
    main()
