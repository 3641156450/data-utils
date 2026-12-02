# -*- coding: utf-8 -*-
"""第四遍全量人工复核执行：按逐条读过的清单剔除 + 干净源补量 + 全量终检 + 原子覆盖。

与第三轮的区别：
  - 剔除依据改为公司名关键词（hit_reason），不用行号——多轮补量后行号已漂移。
  - 历史所有被剔名汇总成 REMOVED_NAMES，补量粗筛/循环/终检三处都排除，防回流。
  - 终检在原有 bad_reason / sensitive_hit / classify 之外，再加 hit_reason(第四轮)。

用法：
  python -X utf8 apply_human_review4_20261202.py --dry-run
  python -X utf8 apply_human_review4_20261202.py --dry-run --show-all
  python -X utf8 apply_human_review4_20261202.py
"""
import argparse
import csv
import os
import shutil
import sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))
DATA = os.path.join(BASE, 'data')
BACKUP_DIR = os.path.join(BASE, 'backup')

import boss_rules
from rescreen_delivery_20261202 import read_xlsx, write_xlsx, classify, company_key
from suppression_filter import build_suppression, phone8
from sensitive_filter import sensitive_hit
from _human2_bad_names import bad_reason, norm
from _v4_remove_list import hit_reason
from apply_human_review3_20261202 import v3_residual
from _v3_added_bad import is_added_bad
from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history

CURRENT = os.path.join(OUT, '20261202_10000.xlsx')
POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
AUDIT = os.path.join(OUT, 'human_review4_removed_20261202.csv')
TARGET = 10000

# 历次人工复核被剔过的公司名，一律不再补回
AUDITS = (
    'sensitive_removed_20261202.csv',
    'human_review_removed_20261202.csv',
    'human_review2_removed_20261202.csv',
    'human_review3_removed_20261202.csv',
    'human_review3_added_fix_20261202.csv',
)


def load_removed_names():
    s = set()
    for fn in AUDITS:
        p = os.path.join(OUT, fn)
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                nm = norm(r.get('公司名稱', ''))
                if nm:
                    s.add(nm)
    # 繁简写法差异（BAD_NAME 只有繁体「養和」）
    s.add(norm('养和堂 (观塘)'))
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--show-all', action='store_true')
    args = ap.parse_args()

    ok, issues = boss_rules.audit()
    if not ok:
        print('[规则自检失败]', issues)
        sys.exit(3)
    print('[规则自检] 全绿')

    head, rows = read_xlsx(CURRENT)
    print('当前交付件 %d 条' % len(rows))
    hist = load_history()
    removed_names = load_removed_names()
    print('历史被剔名库 %d 个' % len(removed_names))

    # 1) 剔除：第四轮人工判定 + 撞已交付历史号
    kept, removed, removed_clash = [], [], []
    for i, r in enumerate(rows, 1):
        why = hit_reason(r.get('公司名稱', ''))
        if why:
            removed.append((i, r, '第四轮人工判定 / ' + why))
        elif phone8(r.get('電話', '')) in hist:
            removed_clash.append((i, r, '撞已交付历史号'))
        else:
            kept.append(r)
    print('剔除 %d (第四轮人工) + %d (撞已交付) | 保留 %d' % (
        len(removed), len(removed_clash), len(kept)))
    for i, r, why in removed:
        print('  剔 %5d | %-14s | %s | %s' % (
            i, why, norm(r.get('公司名稱', '')), r.get('電話', '')))
    for i, r, why in removed_clash:
        print('  剔 %5d | 撞已交付 | %s | %s' % (
            i, norm(r.get('公司名稱', '')), r.get('電話', '')))

    need = TARGET - len(kept)
    print('需补 %d 条' % need)

    sup = build_suppression()
    seen_p = {phone8(r.get('電話', '')) for r in kept}
    seen_n = {company_key(r.get('公司名稱', '')) for r in kept
              if len(company_key(r.get('公司名稱', ''))) >= 3}
    bad_p = {phone8(r.get('電話', '')) for _, r, _ in removed + removed_clash}
    bad_n = {norm(r.get('公司名稱', '')) for _, r, _ in removed + removed_clash}

    # 2) 干净源补量：排除 Overture 脏源、D 盘镜像、备份池、抑制表、历史撞号、历史被剔名
    EXT_CAT = {'商貿服务', '商贸服务', '专业服务', '美容美发', '设计服务',
               '制造', '制造维修', '贸易', '电子机电', '建筑工程',
               '服装纺织', '珠宝首饰', '物流运输', '印刷包装', '餐饮食品'}
    pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
    cand = [r for r in pool
            if (r.get('數據源') or '').strip() in CLEAN_SRC
            and (r.get('類別') or '').strip() in EXT_CAT
            and not BAD_NAME.search(r.get('公司名稱', ''))
            and not v3_residual(r.get('公司名稱', ''))
            and not is_added_bad(r.get('公司名稱', ''))
            and not hit_reason(r.get('公司名稱', ''))
            and norm(r.get('公司名稱', '')) not in removed_names
            and phone8(r.get('電話', '')) not in seen_p
            and phone8(r.get('電話', '')) not in hist
            and phone8(r.get('電話', '')) not in bad_p
            and norm(r.get('公司名稱', '')) not in bad_n]
    print('干净源候选(粗筛) %d 条' % len(cand))

    added, skip_cnt = [], Counter()
    for r in cand:
        if len(added) >= need:
            break
        name = r.get('公司名稱', '')
        if bad_reason(name):
            skip_cnt['第二轮人工残留'] += 1
            continue
        if v3_residual(name):
            skip_cnt['第三轮特征残留'] += 1
            continue
        if is_added_bad(name):
            skip_cnt['补入复核残留'] += 1
            continue
        if hit_reason(name):
            skip_cnt['第四轮人工残留'] += 1
            continue
        if norm(name) in removed_names:
            skip_cnt['历史被剔名'] += 1
            continue
        why = sensitive_hit(name, r.get('類別', ''))
        if why:
            skip_cnt['敏感'] += 1
            continue
        hit = classify(r, seen_p, seen_n, sup)
        if hit:
            skip_cnt['硬规则'] += 1
            continue
        added.append(r)
        seen_p.add(phone8(r.get('電話', '')))
        k = company_key(name)
        if k and len(k) >= 3:
            seen_n.add(k)
    print('补入 %d | 跳过 %s' % (len(added), dict(skip_cnt)))
    print('补入源分布 %s' % dict(Counter((r.get('數據源') or '').strip() for r in added)))
    print('补入类别分布 %s' % dict(Counter((r.get('類別') or '').strip() for r in added)))
    print('补入清单%s:' % ('(全部)' if args.show_all else '(前15)'))
    for r in (added if args.show_all else added[:15]):
        print('  %s | %s | %s' % ((r.get('類別') or '').strip(),
                                  norm(r.get('公司名稱', '')), (r.get('數據源') or '').strip()))

    final = kept + added
    if len(added) < need:
        print('[补量不足] 缺 %d 条, 不写盘' % (need - len(added)))
        sys.exit(2)

    # 3) 全量终检：四把人工尺 + 硬规则 + 去重
    print('\n===== 全量终检 =====')
    cp, cn, bad = set(), set(), Counter()
    for r in final:
        nm = r.get('公司名稱', '')
        if bad_reason(nm):
            bad['第二轮人工残留'] += 1
            continue
        if v3_residual(nm):
            bad['第三轮特征残留'] += 1
            continue
        if is_added_bad(nm):
            bad['补入复核残留'] += 1
            continue
        why4 = hit_reason(nm)
        if why4:
            bad['第四轮人工残留:' + why4] += 1
            continue
        if norm(nm) in removed_names:
            bad['历史被剔名'] += 1
            continue
        why = sensitive_hit(nm, r.get('類別', ''))
        if why:
            bad['敏感'] += 1
            continue
        hit = classify(r, cp, cn, sup)
        if hit:
            bad[hit[0]] += 1
            continue
        cp.add(phone8(r.get('電話', '')))
        k = company_key(nm)
        if k and len(k) >= 3:
            cn.add(k)
    print('违规 %d %s' % (sum(bad.values()), dict(bad)))
    phones = [phone8(r.get('電話', '')) for r in final]
    clash = sum(1 for p in phones if p in hist)
    print('唯一号 %d/%d | 空号 %d | 撞已交付 %d' % (
        len(set(phones)), len(phones), sum(1 for p in phones if not p), clash))

    if bad or clash or len(set(phones)) != len(phones) or len(final) != TARGET:
        print('[终检未过] 不写盘')
        sys.exit(2)

    if args.dry_run:
        print('\n[dry-run] 未写盘')
        return

    # 4) 原子覆盖（先备份原件，已存在则不覆盖备份）
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = '20261202_10000_pre_human4'
    for ext in ('xlsx', 'csv'):
        src = os.path.join(OUT, '20261202_10000.' + ext)
        dst = os.path.join(BACKUP_DIR, stamp + '.' + ext)
        if not os.path.exists(dst):
            shutil.copy2(src, dst)

    csv_path = os.path.join(OUT, '20261202_10000.csv')
    tmp = csv_path + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=head, extrasaction='ignore')
        w.writeheader()
        w.writerows(final)
    os.replace(tmp, csv_path)
    write_xlsx(os.path.join(OUT, '20261202_10000.xlsx'), head, final)

    # 5) 剔除留档
    t = AUDIT + '.tmp'
    with open(t, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['原行号', '公司名稱', '電話', '判定原因', '來源鏈接'])
        for i, r, why in removed + removed_clash:
            w.writerow([i, norm(r.get('公司名稱', '')), r.get('電話', ''),
                        why, r.get('來源鏈接', '')])
    os.replace(t, AUDIT)
    print('\n覆盖写出 -> 20261202_10000.xlsx/.csv')
    print('剔除留档 -> human_review4_removed_20261202.csv (%d 条)' % (
        len(removed) + len(removed_clash)))


if __name__ == '__main__':
    main()
