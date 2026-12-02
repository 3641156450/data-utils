# -*- coding: utf-8 -*-
"""按人工复核结果剔除交付件问题条目 + 从干净源补量到10000 + 终检 + 原子覆盖.

人工判定来源(已落盘):
  deliverables/人工复核_前6000问题_20261202.csv   64 条 (行号1-6000)
  deliverables/人工复核问题清单_20261202.csv      276 条 (行号6001-10000)
补量源: 备用池里排除当前交付号+抑制表+已交付历史后, 仅取干净商户/B2B目录源,
        只用明确实业类别 + 名字黑名单, 逐条过 sensitive_hit + 硬规则双筛.
用法:
  python -X utf8 apply_human_review_20261202.py --dry-run
  python -X utf8 apply_human_review_20261202.py
"""
import argparse
import csv
import os
import re
import sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))
DATA = os.path.join(BASE, 'data')

import ban_rules, boss_rules
from rescreen_delivery_20261202 import read_xlsx, write_xlsx, classify, company_key
from suppression_filter import build_suppression, phone8
from sensitive_filter import sensitive_hit

CURRENT = os.path.join(OUT, '20261202_10000.xlsx')
LIST_FRONT = os.path.join(OUT, '人工复核_前6000问题_20261202.csv')
LIST_BACK = os.path.join(OUT, '人工复核问题清单_20261202.csv')
POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
HISTORY = os.path.join(DATA, 'delivered_history.txt')
DEDUCED = os.path.join(DATA, 'hk_contacts_deliver_60000.csv')
BACKUP_DIR = os.path.join(BASE, 'backup')
TARGET = 10000

# 补量: 只用干净商户/B2B源(排除 Overture 脏源)
CLEAN_SRC = {
    'Opendi HK 商户目录', 'HotFrog HK 商户目录', 'OpenStreetMap POI',
    'Kompass HK B2B名录', 'TripAdvisor HK 商户', 'HK 商场店铺目录',
}
# 补量: 明确实业类别 (商贸服务/专业服务/设计服务/美容美发太杂,整类跳过)
SAFE_CAT = {
    '餐饮食品', '制造', '制造维修', '贸易', '电子机电', '建筑工程',
    '服装纺织', '珠宝首饰', '物流运输', '印刷包装',
}
# 补量: 名字黑名单(人工尺度: 一丝拿不准就不要)
BAD_NAME = re.compile(
    r'药|藥|健康|医疗|醫療|診所|诊所|医院|醫院|biotech|pharma|health|cancer|clinic|'
    r'dental|康复|康復|rehabilitation|endoscopy|養和|同仁堂|'
    r'金融|資本|资本|資產|资产|信托|信託|銀行|银行|asset|capital|finance|bank|'
    r'money|payment|pay\b|cash|crypto|投資|投资|保险|保險|'
    r'教育|學校|学校|school|education|english|language|語言|语言|培训|培訓|'
    r'留学|留學|institut|academy|大学|大學|'
    r'寺|廟|庙|佛|齋|斋|素食|教會|教会|基督|道壇|道坛|gospel|church|christian|'
    r'buddhis|恩典|bethel|'
    r'協會|协会|商會|商会|工會|工会|association|society|政府|government|department|'
    r'环保|環保|green@|捐血|donor|殡葬|殯葬|善終|善终|成人|色情|賭|赌|'
    r'會計|会计|accountant|\bcpa\b|律師|律师|lawyer|秘書|秘书|secretar',
    re.I,
)


def load_bad_rows():
    """按交付件行号读取人工判定问题行号(1-based 数据行)."""
    rows = set()
    for p in (LIST_FRONT, LIST_BACK):
        with open(p, encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                ln = (r.get('行号') or r.get('行號') or '').strip()
                if ln.isdigit():
                    rows.add(int(ln))
    return rows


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
    args = ap.parse_args()

    ok, issues = boss_rules.audit()
    if not ok:
        print('[规则自检失败]', issues)
        sys.exit(3)
    print('[规则自检] 全绿')

    head, rows = read_xlsx(CURRENT)
    print('当前交付件 %d 条' % len(rows))
    bad_ln = load_bad_rows()
    print('人工判定问题 %d 条' % len(bad_ln))

    hist = load_history()

    # 1) 剔除 (人工清单行号 + 撞已交付历史号)
    kept, removed, removed_clash = [], [], []
    for i, r in enumerate(rows, 1):
        if i in bad_ln:
            removed.append((i, r))
        elif phone8(r.get('電話', '')) in hist:
            removed_clash.append((i, r))
        else:
            kept.append(r)
    # 复核: 清单行号全部命中
    hit_ln = {i for i, _ in removed}
    miss = bad_ln - hit_ln
    if miss:
        print('[行号未命中] %s' % sorted(miss)[:20])
        sys.exit(2)
    print('剔除 %d (人工清单) + %d (撞已交付) | 保留 %d' % (
        len(removed), len(removed_clash), len(kept)))

    need = TARGET - len(kept)
    print('需补 %d 条' % need)

    sup = build_suppression()
    seen_p = {phone8(r.get('電話', '')) for r in kept}
    seen_n = {company_key(r.get('公司名稱', '')) for r in kept
              if len(company_key(r.get('公司名稱', ''))) >= 3}

    # 2) 干净源候选
    pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
    cand = [r for r in pool
            if (r.get('數據源') or '').strip() in CLEAN_SRC
            and (r.get('類別') or '').strip() in SAFE_CAT
            and not BAD_NAME.search(r.get('公司名稱', ''))
            and phone8(r.get('電話', '')) not in seen_p
            and phone8(r.get('電話', '')) not in hist]
    print('干净源候选(粗筛) %d 条' % len(cand))

    added, skip_cnt = [], Counter()
    for r in cand:
        if len(added) >= need:
            break
        name = r.get('公司名稱', '')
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
    for r in added[:8]:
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

    # 4) 原子覆盖 (先备份原件)
    os.makedirs(BACKUP_DIR, exist_ok=True)
    import shutil
    stamp = '20261202_10000_pre_human'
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
    audit = os.path.join(OUT, 'human_review_removed_20261202.csv')
    t = audit + '.tmp'
    with open(t, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['原行号', '公司名稱', '電話', '來源鏈接'])
        for i, r in removed:
            w.writerow([i, r.get('公司名稱', ''), r.get('電話', ''), r.get('來源鏈接', '')])
        for i, r in removed_clash:
            w.writerow([i, r.get('公司名稱', ''), r.get('電話', ''), r.get('來源鏈接', '')])
    os.replace(t, audit)
    print('\n覆盖写出 -> 20261202_10000.xlsx/.csv')
    print('剔除留档 -> human_review_removed_20261202.csv (%d 条)' % (
        len(removed) + len(removed_clash)))


if __name__ == '__main__':
    main()
