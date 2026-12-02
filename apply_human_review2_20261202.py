# -*- coding: utf-8 -*-
"""第二遍人工复核：按人工判定清单(公司名)剔除 + 干净源补量 + 全量终检 + 原子覆盖。

与第一遍的区别：
  - 剔除依据是公司名(解码 \\uXXXX 后精确/子串匹配)，不再用会漂移的行号。
  - 补量候选显式排除本轮被剔的电话和公司名，避免"剔完又补回来"。
  - 终检同时跑 bad_reason / sensitive_hit / classify 三把尺子。

用法：
  python -X utf8 apply_human_review2_20261202.py --dry-run
  python -X utf8 apply_human_review2_20261202.py
"""
import argparse
import csv
import os
import re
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

CURRENT = os.path.join(OUT, '20261202_10000.xlsx')
POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
HISTORY = os.path.join(DATA, 'delivered_history.txt')
DEDUCED = os.path.join(DATA, 'hk_contacts_deliver_60000.csv')
AUDIT = os.path.join(OUT, 'human_review2_removed_20261202.csv')
TARGET = 10000

CLEAN_SRC = {
    'Opendi HK 商户目录', 'HotFrog HK 商户目录', 'OpenStreetMap POI',
    'Kompass HK B2B名录', 'TripAdvisor HK 商户', 'HK 商场店铺目录',
}
SAFE_CAT = {
    '餐饮食品', '制造', '制造维修', '贸易', '电子机电', '建筑工程',
    '服装纺织', '珠宝首饰', '物流运输', '印刷包装',
}
BAD_NAME = re.compile(
    r'药|藥|健康|医疗|醫療|診所|诊所|医院|醫院|biotech|pharma|health|cancer|clinic|'
    r'dental|康复|康復|rehabilitation|endoscopy|養和|同仁堂|'
    r'金融|資本|资本|資產|资产|信托|信託|銀行|银行|asset|capital|finance|bank|'
    r'money|payment|pay\b|cash|crypto|投資|投资|保险|保險|'
    r'教育|學校|学校|school|education|english|language|語言|语言|培训|培訓|'
    r'留学|留學|institut|academy|大学|大學|'
    r'寺|廟|庙|佛|素食|教會|教会|基督|道壇|道坛|gospel|church|christian|'
    r'buddhis|恩典|bethel|'
    r'協會|协会|商會|商会|工會|工会|association|society|政府|government|department|'
    r'环保|環保|green@|捐血|donor|殡葬|殯葬|善終|善终|成人|色情|賭|赌|'
    r'會計|会计|accountant|\bcpa\b|律師|律师|lawyer|秘書|秘书|secretar|'
    r'旅行社|travel|tour|地產|地产|物業|物业|realestate',
    re.I,
)


def load_history():
    h = set()
    for p in (HISTORY, DEDUCED):
        if os.path.exists(p):
            with open(p, encoding='utf-8', errors='ignore') as f:
                for line in f:
                    d = phone8(line)
                    if d:
                        h.add(d)
    return h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--show-all', action='store_true', help='打印全部补入条目供人工过目')
    args = ap.parse_args()

    ok, issues = boss_rules.audit()
    if not ok:
        print('[规则自检失败]', issues)
        sys.exit(3)
    print('[规则自检] 全绿')

    head, rows = read_xlsx(CURRENT)
    print('当前交付件 %d 条' % len(rows))
    hist = load_history()

    # 1) 剔除：人工判定(公司名) + 撞已交付历史号
    kept, removed, removed_clash = [], [], []
    for i, r in enumerate(rows, 1):
        res = bad_reason(r.get('公司名稱', ''))
        if res:
            removed.append((i, r, '%s / %s' % (res[0], res[1])))
        elif phone8(r.get('電話', '')) in hist:
            removed_clash.append((i, r, '撞已交付历史号'))
        else:
            kept.append(r)
    print('剔除 %d (人工判定) + %d (撞已交付) | 保留 %d' % (
        len(removed), len(removed_clash), len(kept)))
    for i, r, why in removed[:12]:
        print('  剔 %d | %s | %s' % (i, norm(r.get('公司名稱', '')), why))
    if len(removed) > 12:
        print('  ... 其余 %d 条见留档' % (len(removed) - 12))

    need = TARGET - len(kept)
    print('需补 %d 条' % need)

    sup = build_suppression()
    seen_p = {phone8(r.get('電話', '')) for r in kept}
    seen_n = {company_key(r.get('公司名稱', '')) for r in kept
              if len(company_key(r.get('公司名稱', ''))) >= 3}
    # 本轮被剔的名字/电话也拉黑，防止补量时原样补回
    bad_p = {phone8(r.get('電話', '')) for _, r, _ in removed + removed_clash}
    bad_n = {norm(r.get('公司名稱', '')) for _, r, _ in removed + removed_clash}

    # 2) 干净源补量（排除当前交付号 + 抑制表 + 已交付6万 + 本轮剔除）
    pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
    cand = [r for r in pool
            if (r.get('數據源') or '').strip() in CLEAN_SRC
            and (r.get('類別') or '').strip() in SAFE_CAT
            and not BAD_NAME.search(r.get('公司名稱', ''))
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
            skip_cnt['人工判定残留'] += 1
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
    print('补入 %d | 跳过 %s | 源分布 %s' % (
        len(added), dict(skip_cnt),
        dict(Counter((r.get('數據源') or '').strip() for r in added))))
    print('补入类别分布 %s' % dict(Counter((r.get('類別') or '').strip() for r in added)))
    print('补入样本(前8):')
    if args.show_all:
        for j, r in enumerate(added, 1):
            print('  %d|%s|%s|%s' % (j, (r.get('類別') or '').strip(),
                                      r.get('公司名稱', ''), (r.get('數據源') or '').strip()))
    for r in ([] if args.show_all else added[:8]):
        print('  %s | %s | %s' % ((r.get('類別') or '').strip(),
                                  r.get('公司名稱', ''), (r.get('數據源') or '').strip()))

    final = kept + added
    if len(added) < need:
        print('[补量不足] 缺 %d 条, 不写盘' % (need - len(added)))
        sys.exit(2)

    # 3) 全量终检
    print('\n===== 全量终检 =====')
    cp, cn, bad = set(), set(), Counter()
    for r in final:
        res = bad_reason(r.get('公司名稱', ''))
        if res:
            bad['人工判定残留'] += 1
            continue
        why = sensitive_hit(r.get('公司名稱', ''), r.get('類別', ''))
        if why:
            bad['敏感'] += 1
            continue
        hit = classify(r, cp, cn, sup)
        if hit:
            bad[hit[0]] += 1
            continue
        cp.add(phone8(r.get('電話', '')))
        k = company_key(r.get('公司名稱', ''))
        if k and len(k) >= 3:
            cn.add(k)
    print('违规 %d %s' % (sum(bad.values()), dict(bad)))
    phones = [phone8(r.get('電話', '')) for r in final]
    print('唯一号 %d/%d | 空号 %d' % (len(set(phones)), len(phones),
                                    sum(1 for p in phones if not p)))
    clash = sum(1 for p in phones if p in hist)
    print('撞已交付号 %d' % clash)

    if bad or clash or len(set(phones)) != len(phones) or len(final) != TARGET:
        print('[终检未过] 不写盘')
        sys.exit(2)

    if args.dry_run:
        print('\n[dry-run] 未写盘')
        return

    # 4) 原子覆盖（先备份原件，已存在则不覆盖备份）
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = '20261202_10000_pre_human2'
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
    print('剔除留档 -> human_review2_removed_20261202.csv (%d 条)' % (
        len(removed) + len(removed_clash)))


if __name__ == '__main__':
    main()
