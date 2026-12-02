# -*- coding: utf-8 -*-
"""生成 1 万条交付物(2026-12-02) —— 新源优先 + 三层去重 + Excel/CSV 双份.
口径: 新源全量入 -> 老源按池序补足到目标条数; 抑制表剔已交付/客户号, 同批同号去重, 同名只留1.
用法: python -X utf8 make_delivery_20261202.py [--n 10000] [--out-dir ../../]
输出: 交付候选_10000_20261202.csv / .xlsx 到 --out-dir, 并打印源分布.
"""
import argparse
import csv
import os
import sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from suppression_filter import (build_suppression, filter_rows, load_known_sources,
                                 HISTORY, DATA, FIELDS, phone8)
from openpyxl import Workbook

DELIVER_60000 = os.path.join(DATA, 'hk_contacts_deliver_60000.csv')
POOL = os.path.join(DATA, 'hk_contacts_backup.csv')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=10000, help='交付条数, 默认 10000')
    ap.add_argument('--input', default=POOL, help='输入池 CSV')
    ap.add_argument('--out-dir', default=os.path.abspath(os.path.join(BASE, '..')),
                    help='输出目录, 默认 deliverables/')
    ap.add_argument('--history', default=HISTORY)
    ap.add_argument('--known-source-file', default=DELIVER_60000)
    args = ap.parse_args()

    rows = list(csv.DictReader(open(args.input, encoding='utf-8-sig')))
    print(f'输入池 {len(rows)} 行')

    # 分离新源/老源
    known = load_known_sources(args.known_source_file)
    new = [r for r in rows if (r.get('數據源') or '').strip() not in known]
    old = [r for r in rows if (r.get('數據源') or '').strip() in known]
    print(f'新源 {len(new)} / 老源 {len(old)} (老源站点: {sorted(known)})')

    # 新源在前, 老源在后
    ordered = new + old
    sup = build_suppression(args.history)

    # 先全量过滤(不截断), 看新源实际能净多少
    kept_all, _ = filter_rows(ordered, sup, log=lambda s: print(s))
    new_kept = sum(1 for r in kept_all if (r.get('數據源') or '').strip() not in known)
    print(f'全量过滤后净 {len(kept_all)} (其中新源 {new_kept})')

    if len(kept_all) < args.n:
        print(f'[警告] 干净候选仅 {len(kept_all)} < 目标 {args.n}, 按实际全量交付')
        kept = kept_all
    else:
        kept = kept_all[:args.n]

    # 源分布
    src = Counter((r.get('數據源') or '').strip() for r in kept)
    n_new = sum(n for s, n in src.items() if s not in known)
    print(f'\n=== 交付件 {len(kept)} 条 | 新源 {n_new} ({n_new/len(kept)*100:.1f}%) / 老源 {len(kept)-n_new} ===')
    for s, c in src.most_common():
        print(f'  {"新源" if s not in known else "老源"} {c:6}  {s}')

    # 质量自检 —— 2026-12-02 修正: 之前只查禁行业/电话空/E164,
    # 漏了 R3 名嵌网址/名字过短, 导致 35 条垃圾混进交付件。现改为调用
    # rescreen_delivery.classify 全规则(8条原话全部口径)复检每行。
    import boss_rules
    from rescreen_delivery_20261202 import classify
    ok_rules, issues = boss_rules.audit()
    if not ok_rules:
        print('[规则自检失败] ' + '; '.join(issues))
        raise SystemExit(3)
    sup_check = build_suppression(args.history)
    seen_p, seen_n = set(), set()
    bad_rows = []
    for r in kept:
        hit = classify(r, seen_p, seen_n, sup_check)
        if hit:
            bad_rows.append((hit[0], r.get('公司名稱', '')))
        else:
            seen_p.add(phone8(r.get('電話', '')))
            nk = boss_rules.company_key(r.get('公司名稱', ''))
            if nk and len(nk) >= 3:
                seen_n.add(nk)
    print(f'全规则自检(8条): 违规 {len(bad_rows)} / 净 {len(kept)-len(bad_rows)}')
    for reason, name in bad_rows[:10]:
        print(f'  违规 {reason}: {name[:30]}')
    if bad_rows:
        print('[警告] 生成器内仍有违规行, 交付前必须过 rescreen_delivery 复筛')

    # 落盘 CSV(原子) + Excel
    os.makedirs(args.out_dir, exist_ok=True)
    csv_path = os.path.join(args.out_dir, '交付候选_10000_20261202.csv')
    xlsx_path = os.path.join(args.out_dir, '交付候选_10000_20261202.xlsx')
    fields = list(kept[0].keys()) if kept else FIELDS

    tmp = csv_path + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(kept)
    os.replace(tmp, csv_path)

    wb = Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(fields)
    for r in kept:
        ws.append([r.get(k, '') for k in fields])
    ws.freeze_panes = 'A2'
    widths = {'公司名稱': 34, '電話': 16, '號碼類型': 12, '郵箱': 30,
              '數據源': 14, '來源鏈接': 46, '類別': 20}
    from openpyxl.utils import get_column_letter
    for i, k in enumerate(fields, 1):
        ws.column_dimensions[get_column_letter(i)].width = widths.get(k, 16)
    wb.save(xlsx_path)

    print(f'\n写出 -> {csv_path}')
    print(f'写出 -> {xlsx_path}')


if __name__ == '__main__':
    main()
