# -*- coding: utf-8 -*-
"""第五轮人工复核：剔第五轮 216 条人工判定问题 + 干净源补量 + 全量终检 + 覆盖写回。

判定清单 _v5_remove_list.py 是人工逐条读 10000 条后形成的，脚本只执行。
补量继续限定干净源，排除 Overture 脏源 / D 盘镜像 / 备份池 / 抑制表 /
已交付 6 万 / 所有历史被剔名 / 会计师专业服务目录。

用法：
  python -X utf8 apply_human_review5_20261202.py --dry-run [--show-all]
  python -X utf8 apply_human_review5_20261202.py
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
from _v4_remove_list import hit_reason as v4_hit
from _v5_remove_list import hit_reason as v5_hit
from apply_human_review3_20261202 import v3_residual
from _v3_added_bad import is_added_bad
from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history
from apply_human_review4_20261202 import load_removed_names
from apply_v4_unicode_fix import BLOCK_24

CURRENT = os.path.join(OUT, '20261202_10000.xlsx')
POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
AUDIT = os.path.join(OUT, 'human_review5_removed_20261202.csv')
TARGET = 10000

PRO_BLOCK = re.compile(
    r'certified public|acctnts|accountants?|\bc\s*p\s*a\b|auditor|taxation|'
    r'bookkeep|consultants?|\bexecutive\b|\bmgt\b|& associates|&\s*(?:co|company)\b',
    re.I,
)

# 第五轮人工读补入清单（216 条逐条读）结论：
#   Opendi/HotFrog「商贸服务/设计服务/专业服务」段混着两类：
#   (A) 广告/公关/设计/摄影/影视/顾问公司（禁行「传媒/会计」）——不补
#   (B) 美容院/美容产品/化妆品经销（服务零售实业）——前几轮同类均保留，可补
# 采用「商贸段白名单」：商贸/设计/专业服务类别只放行含明确美业/零售实业特征词的，
# 其余（含纯人名）一律不补。这样比堆砌排除词更干净，实业类别完全不受影响。
SOFT_CAT = {'商貿服务', '商贸服务', '专业服务', '设计服务'}
SOFT_ALLOW = re.compile(
    r'beaut|salon|nail|hair|skin|cosmet|parlour|spa\b|tan\b|\bfacial\b|'
    r'massage|美容|美顏|美颜|美甲|美髮|美发|髮廊|发廊|'
    r'皮膚|皮肤|化妝|化妆|彩妝|彩妆|護膚|护肤|纤体|纖體|瘦身'
)

# 医疗/纤体医学边界词，美容院段里也要拦（maxillofacial 含 facial 已用 \b 避开）
NON_IND = re.compile(
    r'slimming|derma|clinic|medical|醫學|医学|'
    r'oral|maxillofacial|\bsurg\b|\bdr\b|dentist|牙科|口腔|外科',
    re.I,
)

# 逐条人工判定：连锁 / 上市 / 金融含糊名，不补
BLOCK_NAME = {
    'châteraisé',            # 日本连锁蛋糕
    '中國海外建築',          # 上市公司中国海外
    'algorithmic trading group atg',  # 金融算法交易含糊
    'international administrators ltd',  # 清盘/行政管理人，金融含糊
    'cheng kwok leung', 'fok eric c k', 'chow chun yin',
    'cheng yu cheung', 'bouveron eric pierre',  # 纯人名含糊
}


def all_hit(name):
    """汇总所有历史人工尺子，返回原因或 None。"""
    if bad_reason(name):
        return '第二轮人工残留'
    if v3_residual(name):
        return '第三轮特征残留'
    if is_added_bad(name):
        return '补入复核残留'
    w4 = v4_hit(name)
    if w4:
        return '第四轮人工残留:' + w4[0]
    w5 = v5_hit(name)
    if w5:
        return '第五轮人工残留:' + w5[0]
    return None


def soft_cat_ok(r):
    """商贸/设计/专业服务类别：只放行含明确美业/零售实业特征词的条目。"""
    cat = (r.get('類別') or '').strip()
    if cat in SOFT_CAT:
        return bool(SOFT_ALLOW.search(norm(r.get('公司名稱', ''))))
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
    removed_names = load_removed_names()
    # 第四轮 BLOCK_24 里「名字含糊」的条目当时只是跳过补量、没进留档，
    # 这里显式并入，防止第五轮补量再次回流。
    removed_names |= {norm(x) for x in BLOCK_24}

    # 1) 第五轮人工剔除
    kept, removed = [], []
    for i, r in enumerate(rows, 1):
        nm = r.get('公司名稱', '')
        w = v5_hit(nm)
        if w:
            removed.append((i, r, '第五轮人工判定:' + w[0] + '/' + w[1]))
            continue
        kept.append(r)
    print('第五轮剔除 %d | 保留 %d' % (len(removed), len(kept)))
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
    bad_n = {norm(r.get('公司名稱', '')) for _, r, _ in removed}

    # 2) 干净源补量
    # 第五轮：实业类别优先补；商贸服务/设计服务段靠 NON_IND+PRO_BLOCK 拦掉
    # 广告公关/会计/设计后，剩下的美容美发/零售实业可放行补足
    EXT_CAT = {'制造', '制造维修', '贸易', '电子机电', '建筑工程',
               '服装纺织', '珠宝首饰', '物流运输', '印刷包装', '餐饮食品',
               '商貿服务', '商贸服务', '专业服务', '美容美发', '设计服务'}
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
            and phone8(r.get('電話', '')) not in seen_p
            and phone8(r.get('電話', '')) not in hist
            and phone8(r.get('電話', '')) not in bad_p]
    GOOD_CAT = {'制造', '制造维修', '贸易', '电子机电', '建筑工程',
                '服装纺织', '珠宝首饰', '物流运输', '印刷包装', '餐饮食品'}
    cand.sort(key=lambda r: 0 if (r.get('類別') or '').strip() in GOOD_CAT else 1)
    print('干净源候选(粗筛) %d 条 | 实业优先已排序' % len(cand))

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
        if name in BLOCK_NAME:
            skip_cnt['人工含糊名'] += 1
            continue
        w = all_hit(name)
        if w:
            skip_cnt[w.split(':')[0]] += 1
            continue
        if name in removed_names:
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
        r = dict(r)
        added.append(r)
        seen_p.add(phone8(r.get('電話', '')))
        k = company_key(name)
        if k and len(k) >= 3:
            seen_n.add(k)
    print('补入 %d | 跳过 %s' % (len(added), dict(skip_cnt)))
    print('补入源分布 %s' % dict(Counter((r.get('數據源') or '').strip() for r in added)))
    print('补入清单%s:' % ('(全部)' if args.show_all else '(前20)'))
    for r in (added if args.show_all else added[:20]):
        print('  %s | %s | %s' % ((r.get('類別') or '').strip(),
                                  norm(r.get('公司名稱', '')), (r.get('電話') or '').strip()))

    final = kept + added
    if len(added) < need:
        print('[补量不足] 缺 %d 条, 不写盘' % (need - len(added)))
        sys.exit(2)

    # 3) 全量终检：叠加所有尺子
    print('\n===== 全量终检 =====')
    cp, cn, bad = set(), set(), Counter()
    for r in final:
        nm = r.get('公司名稱', '')
        if '\\u' in nm:
            bad['unicode转义残留'] += 1
            continue
        w = all_hit(nm)
        if w:
            bad[w.split(':')[0]] += 1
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

    # 4) 原子覆盖
    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = '20261202_10000_pre_human5'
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
    print('留档 -> human_review5_removed_20261202.csv (%d 条)' % len(removed))


if __name__ == '__main__':
    main()
