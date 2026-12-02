# -*- coding: utf-8 -*-
"""按敏感口径剔除交付件有问题条目 + 从候选池补齐 10000 + 全量终检 + 原子覆盖.

流程:
  1 读 20261202_10000.xlsx (当前交付件)
  2 逐条过敏感口径(sensitive_hit) + 硬规则(ban_rules) -> 剔除有问题
  3 从候选池按同口径补差额(排除已交付号/抑制表/同名/雷)
  4 合并后全量终检(硬规则+敏感+电话E164+唯一号+唯一名+抑制表撞号)
  5 终检全绿才原子写回 20261202_10000.xlsx/.csv (原件已备份 backup/)
用法: python -X utf8 apply_sensitive_20261202.py [--dry-run]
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
POOL = os.path.join(BASE, '交付候选_20261202.csv')
KNOWN_SRC = os.path.join(DATA, 'hk_contacts_deliver_60000.csv')
TARGET = 10000
PHONE_RE = re.compile(r'^[+]?[0-9()\-\s]{7,20}$')
MAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def full_check(row, seen_p, seen_n, sup):
    """合并终检: 硬规则 + 敏感 + 电话/邮箱 + 抑制表 + 同批去重. 返回 None 或 (原因,词)."""
    name, phone, mail = row.get('公司名稱', ''), row.get('電話', ''), row.get('郵箱', '')
    link, cat = row.get('來源鏈接', ''), row.get('類別', '')
    # 敏感口径(用户拍板: 非常确定没问题才留)
    why = sensitive_hit(name, cat)
    if why:
        return ('敏感有问题', why)
    # 硬规则全套(复用 rescreen.classify 的 R1/R2/R3)
    hit = classify(row, seen_p, seen_n, sup)
    if hit:
        return hit
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true', help='只报告不写盘')
    ap.add_argument('--pool', default=POOL)
    args = ap.parse_args()

    ok, issues = boss_rules.audit()
    if not ok:
        print('[规则自检失败]', issues); sys.exit(3)
    print('[规则自检] 全绿')

    head, rows = read_xlsx(CURRENT)
    print(f'读当前交付件: {len(rows)} 条 | 列头 {head}')

    sup = build_suppression()
    known_src = load_known_sources(KNOWN_SRC)

    # ---- 1 剔除 ----
    kept, removed = [], []
    reason_cnt = Counter()
    for r in rows:
        why = sensitive_hit(r.get('公司名稱', ''), r.get('類別', ''))
        if why:
            removed.append((r, why))
            reason_cnt[why.split('[')[0]] += 1
        else:
            kept.append(r)
    print(f'\n===== 敏感剔除 =====')
    for k, n in reason_cnt.most_common():
        print(f'  {n:5} {k}')
    print(f'剔除 {len(removed)} | 保留 {len(kept)}')

    need = TARGET - len(kept)
    print(f'\n需补 {need} 条')

    added = []
    if need > 0:
        pool = list(csv.DictReader(open(args.pool, encoding='utf-8-sig')))
        print(f'候选池 {len(pool)} 条')
        seen_p = {phone8(r.get('電話', '')) for r in kept}
        seen_n = {company_key(r.get('公司名稱', '')) for r in kept
                  if len(company_key(r.get('公司名稱', ''))) >= 3}
        # 新源优先(与既有 topup 脚本同策略)
        cand = [r for r in pool if phone8(r.get('電話', '')) not in seen_p]
        cand.sort(key=lambda r: (r.get('數據源', '').strip() not in known_src))
        for r in cand:
            if len(added) >= need:
                break
            if full_check(r, seen_p, seen_n, sup):
                continue
            added.append(r)
            seen_p.add(phone8(r.get('電話', '')))
            k = company_key(r.get('公司名稱', ''))
            if k and len(k) >= 3:
                seen_n.add(k)
        print(f'补入 {len(added)} 条 | 源分布 {dict(Counter((r.get("數據源") or "").strip() for r in added))}')

    final = kept + added
    print(f'\n合并 {len(final)} 条')

    # ---- 4 全量终检 ----
    print('\n===== 全量终检 =====')
    chk_p, chk_n = set(), set()
    bad = Counter()
    for r in final:
        hit = full_check(r, chk_p, chk_n, sup)
        if hit:
            bad[hit[0]] += 1
            continue
        chk_p.add(phone8(r.get('電話', '')))
        k = company_key(r.get('公司名稱', ''))
        if k and len(k) >= 3:
            chk_n.add(k)
    print(f'违规 {sum(bad.values())} {dict(bad)}')
    phones = [phone8(r.get('電話', '')) for r in final]
    print(f'唯一电话 {len(set(phones))}/{len(phones)} | 空号 {sum(1 for p in phones if not p)}')
    delivered = set()
    for line in open(os.path.join(DATA, 'delivered_history.txt'), encoding='utf-8'):
        d = phone8(line)
        if d:
            delivered.add(d)
    clash = sum(1 for p in phones if p in delivered)
    print(f'与已交付撞号 {clash}')
    src = Counter((r.get('數據源') or '').strip() for r in final)
    n_new = sum(v for k, v in src.items() if k not in known_src)
    print(f'源分布: 新源 {n_new} / 老源 {len(final)-n_new}')

    if bad or clash or len(set(phones)) != len(phones) or len(final) != TARGET:
        print('\n[终检未过] 不写盘'); sys.exit(2)

    if args.dry_run:
        print('\n[dry-run] 未写盘'); return

    # ---- 5 原子覆盖 ----
    csv_path = os.path.join(OUT_DIR, f'{TARGET}_sensitive.csv')
    xlsx_path = os.path.join(OUT_DIR, f'{TARGET}_sensitive.xlsx')
    tmp = csv_path + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=head, extrasaction='ignore')
        w.writeheader()
        w.writerows(final)
    os.replace(tmp, csv_path)
    write_xlsx(xlsx_path, head, final)
    # 覆盖正式交付件(原子)
    for src_p, dst_p in ((csv_path, os.path.join(OUT_DIR, f'20261202_{TARGET}.csv')),
                         (xlsx_path, os.path.join(OUT_DIR, f'20261202_{TARGET}.xlsx'))):
        t = dst_p + '.new'
        with open(src_p, 'rb') as fi, open(t, 'wb') as fo:
            fo.write(fi.read())
        os.replace(t, dst_p)
    # 删中间版(敏感版临时名), 保留正式件
    os.remove(csv_path); os.remove(xlsx_path)
    print(f'\n覆盖写出 -> {os.path.join(OUT_DIR, f"20261202_{TARGET}.csv")}')
    print(f'覆盖写出 -> {os.path.join(OUT_DIR, f"20261202_{TARGET}.xlsx")}')

    # 剔除清单留档
    audit = os.path.join(OUT_DIR, 'sensitive_removed_20261202.csv')
    t = audit + '.tmp'
    with open(t, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['公司名稱','電話','判定原因'])
        for r, why in removed:
            w.writerow([r.get('公司名稱',''), r.get('電話',''), why])
    os.replace(t, audit)
    print(f'剔除留档 -> {audit} ({len(removed)} 条)')


if __name__ == '__main__':
    main()
