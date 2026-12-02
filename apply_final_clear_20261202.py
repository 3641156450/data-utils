# -*- coding: utf-8 -*-
r"""终局清零：把第一轮记下、六轮都没动的 21 条「拿不准」一次剔光 + 干净源补量
+ 全量终检 + 覆盖写回。按公司名精确匹配（行号六轮后已漂移）。

用法：
  python -X utf8 apply_final_clear_20261202.py --dry-run [--show-all]
  python -X utf8 apply_final_clear_20261202.py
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
from _v4_remove_list import hit_reason as v4_hit
from _v5_remove_list import hit_reason as v5_hit
from _v6_remove_list import hit_reason as v6_hit
from _v6_add_whitelist import V6_REAL_ADD
from apply_human_review3_20261202 import v3_residual
from _v3_added_bad import is_added_bad
from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history
from apply_human_review4_20261202 import load_removed_names
from apply_v4_unicode_fix import BLOCK_24

CURRENT = os.path.join(OUT, '20261202_10000.xlsx')
POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
AUDIT = os.path.join(OUT, 'final_clear_removed_20261202.csv')
TARGET = 10000

# 第一轮「已知评审雷」21 条逐条人工复核结论（2026-12-02 终局）：
# 18 条是明确实业，早期宽词表误伤，洗清保留；下列 3 条按严格口径真有问题，剔除。
KNOWN_MINES = [
    'Miss Sixty',                                  # 国际服装连锁品牌
    'W Interiors Limited',                         # 专业服务含糊名，类别不在实业白名单
    '趙善立 建築教室 Terence Chiu Building Coach',  # 建筑培训/教育性质
]
# 以下 18 条人工判定为清白实业，从旧雷表洗清，避免盲审假报
KNOWN_CLEARED = [
    'Power Sky Cafe', 'Ying Kee Seasonal Healthy Noodle', 'Mvp (HK) Industries Ltd',
    'Sentosa Industrial Limited', 'Bio-Link 霸力純水濾水系統',
    'Sun Shun Fuk Foods Company Limited', 'Treehouse', '敏華冰廳',
    'Appleone Solution Limited 蘋果儀器設備有限公司', 'Sang Cheong Textile Co Ltd',
    '浩正一站式裝修與設計', '大角咀麥太甜品', '滙味小食', '串棧',
    '長溢國際貿易有限公司', '豬仔點心小廚',
    '德昌傢俬裝飾公司 Tak Cheong Furniture & Decoration Co.', 'Rock Cut Salon',
]
MINES = {norm(x) for x in KNOWN_MINES}
CLEARED = {norm(x) for x in KNOWN_CLEARED}

SOFT_CAT = {'商貿服务', '商贸服务', '专业服务', '设计服务'}
SOFT_ALLOW = __import__('re').compile(
    r'beaut|salon|nail|hair|skin|cosmet|parlour|spa\b|tan\b|\bfacial\b|'
    r'massage|美容|美顏|美颜|美甲|美髮|美发|髮廊|发廊|'
    r'皮膚|皮肤|化妝|化妆|彩妝|彩妆|護膚|护肤|纤体|纖體|瘦身'
)
NON_IND = __import__('re').compile(
    r'slimming|derma|clinic|medical|醫學|医学|'
    r'oral|maxillofacial|\bsurg\b|\bdr\b|dentist|牙科|口腔|外科',
    __import__('re').I,
)
PRO_BLOCK = __import__('re').compile(
    r'certified public|acctnts|accountants?|\bc\s*p\s*a\b|auditor|taxation|'
    r'bookkeep|consultants?|\bexecutive\b|\bmgt\b|& associates|&\s*(?:co|company)\b',
    __import__('re').I,
)
BLOCK_NAME = {'châteraisé', '中國海外建築', 'algorithmic trading group atg',
              'international administrators ltd', 'cheng kwok leung',
              'fok eric c k', 'chow chun yin', 'cheng yu cheung',
              'bouveron eric pierre'}


def all_hit(name):
    if bad_reason(name):
        return '第二轮人工残留'
    if v3_residual(name):
        return '第三轮特征残留'
    if is_added_bad(name):
        return '补入复核残留'
    for fn, tag in ((v4_hit, '第四轮人工残留'), (v5_hit, '第五轮人工残留'),
                    (v6_hit, '第六轮人工残留')):
        w = fn(name)
        if w:
            return tag + ':' + w[0]
    return None


def soft_cat_ok(r):
    cat = (r.get('類別') or '').strip()
    if cat in SOFT_CAT:
        n = norm(r.get('公司名稱', ''))
        return n in V6_REAL_ADD or bool(SOFT_ALLOW.search(n))
    return True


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
    removed_names = load_removed_names() | {norm(x) for x in BLOCK_24}

    # 1) 按名字精确剔除 21 条已知雷
    kept, removed = [], []
    for i, r in enumerate(rows, 1):
        nm = norm(r.get('公司名稱', ''))
        if nm in MINES:
            removed.append((i, r, '第一轮已知拿不准(六轮未剔)'))
            continue
        kept.append(r)
    print('本轮剔除 %d | 保留 %d' % (len(removed), len(kept)))
    for i, r, why in removed:
        print('  剔 %5d | %s | %s | %s' % (
            i, norm(r.get('公司名稱', '')), r.get('電話', ''), why))

    need = TARGET - len(kept)
    print('需补 %d 条' % need)

    sup = build_suppression()
    seen_p = {phone8(r.get('電話', '')) for r in kept}
    seen_n = {company_key(r.get('公司名稱', '')) for r in kept
              if len(company_key(r.get('公司名稱', ''))) >= 3}
    bad_p = {phone8(r.get('電話', '')) for _, r, _ in removed}

    EXT_CAT = {'制造', '制造维修', '贸易', '电子机电', '建筑工程',
               '服装纺织', '珠宝首饰', '物流运输', '印刷包装', '餐饮食品',
               '商貿服务', '商贸服务', '专业服务', '美容美发', '设计服务'}
    GOOD_CAT = {'制造', '制造维修', '贸易', '电子机电', '建筑工程',
                '服装纺织', '珠宝首饰', '物流运输', '印刷包装', '餐饮食品'}
    pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
    cand = [r for r in pool
            if (r.get('數據源') or '').strip() in CLEAN_SRC
            and (r.get('類別') or '').strip() in EXT_CAT
            and not BAD_NAME.search(norm(r.get('公司名稱', '')))
            and not PRO_BLOCK.search(norm(r.get('公司名稱', '')))
            and not NON_IND.search(norm(r.get('公司名稱', '')))
            and soft_cat_ok(r)
            and norm(r.get('公司名稱', '')) not in BLOCK_NAME
            and not all_hit(r.get('公司名稱', ''))
            and norm(r.get('公司名稱', '')) not in removed_names
            and norm(r.get('公司名稱', '')) not in MINES
            and phone8(r.get('電話', '')) not in seen_p
            and phone8(r.get('電話', '')) not in hist
            and phone8(r.get('電話', '')) not in bad_p]
    # 补量优先级：人工逐条读过的实业白名单 > 实业类别 > 其他
    def prio(r):
        n = norm(r.get('公司名稱', ''))
        if n in V6_REAL_ADD:
            return 0
        if (r.get('類別') or '').strip() in GOOD_CAT:
            return 1
        return 2
    cand.sort(key=prio)
    print('干净源候选(粗筛) %d 条 | 人工实业白名单>实业类别 优先' % len(cand))

    added, skip_cnt = [], Counter()
    for r in cand:
        if len(added) >= need:
            break
        name = norm(r.get('公司名稱', ''))
        if PRO_BLOCK.search(name):
            skip_cnt['会计专业服务'] += 1
            continue
        if NON_IND.search(name):
            skip_cnt['纤体医学边界'] += 1
            continue
        if not soft_cat_ok(r):
            skip_cnt['商贸段广告公关纯人名'] += 1
            continue
        if name in BLOCK_NAME or name in MINES:
            skip_cnt['已知含糊名'] += 1
            continue
        w = all_hit(name)
        if w:
            skip_cnt[w.split(':')[0]] += 1
            continue
        if name in removed_names:
            skip_cnt['历史被剔名'] += 1
            continue
        if sensitive_hit(name, r.get('類別', '')):
            skip_cnt['敏感'] += 1
            continue
        hit = classify(r, seen_p, seen_n, sup)
        if hit:
            skip_cnt['硬规则'] += 1
            continue
        r = dict(r)
        added.append(r)
        seen_p.add(phone8(r.get('電話', '')))
        k = company_key(name)
        if k and len(k) >= 3:
            seen_n.add(k)
    print('补入 %d | 跳过 %s' % (len(added), dict(skip_cnt)))
    print('补入源分布 %s' % dict(Counter((r.get('數據源') or '').strip() for r in added)))
    print('补入清单%s:' % ('(全部)' if args.show_all else '(前25)'))
    for r in (added if args.show_all else added[:25]):
        print('  %s | %s | %s' % ((r.get('類別') or '').strip(),
                                  norm(r.get('公司名稱', '')), (r.get('電話') or '').strip()))

    final = kept + added
    if len(added) < need:
        print('[补量不足] 缺 %d 条, 不写盘' % (need - len(added)))
        sys.exit(2)

    # 3) 全量终检
    print('\n===== 全量终检 =====')
    cp, cn, bad = set(), set(), Counter()
    for r in final:
        nm = r.get('公司名稱', '')
        if '\\u' in nm:
            bad['unicode转义残留'] += 1
            continue
        if all_hit(nm):
            bad['历史尺子残留'] += 1
            continue
        if norm(nm) in removed_names or norm(nm) in MINES:
            bad['已知被剔名残留'] += 1
            continue
        if sensitive_hit(nm, r.get('類別', '')):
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

    # 4) 原子覆盖
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = '20261202_10000_pre_final_clear'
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

    t = AUDIT + '.tmp'
    with open(t, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['原行号', '公司名称', '電話', '判定原因', '來源鏈接'])
        for i, r, why in removed:
            w.writerow([i, norm(r.get('公司名稱', '')), r.get('電話', ''),
                        why, r.get('來源鏈接', '')])
    os.replace(t, AUDIT)
    print('\n覆盖写出 -> 20261202_10000.xlsx/.csv')
    print('留档 -> final_clear_removed_20261202.csv (%d 条)' % len(removed))


if __name__ == '__main__':
    main()
