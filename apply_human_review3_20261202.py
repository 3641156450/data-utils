# -*- coding: utf-8 -*-
"""第三遍人工复核执行：按逐条读过确认的清单剔除 + 干净源补量 + 终检 + 原子覆盖。

终检三把尺子 + 第三轮特征残留：
  bad_reason(第二轮) / sensitive_hit / classify / v3_residual(第三轮特征)
行号校验：剔除前校验该行公司名含期望关键词，不符即报错停止。

用法：
  python -X utf8 apply_human_review3_20261202.py --dry-run
  python -X utf8 apply_human_review3_20261202.py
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
from _v3_remove_list import V3_REMOVE
from apply_human_review2_20261202 import (
    load_history, CLEAN_SRC, SAFE_CAT, BAD_NAME,
)

CURRENT = os.path.join(OUT, '20261202_10000.xlsx')
POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
AUDIT = os.path.join(OUT, 'human_review3_removed_20261202.csv')
TARGET = 10000

# 第三轮新增特征：终检与补量都用它，防止把同类问题补回来。
# 只保留"高置信、几乎不会误伤实业"的强特征；宽泛词(如 Park/Theatre/Grace/Dr.)不放入，
# 否则会误伤已在人工复核中确认保留的餐厅/零售，故第三轮残留靠精确名单而非宽泛词。
V3_STRONG = re.compile(
    r'Fitness|Yoga|瑜伽|普拉提|Pilates|Dance|舞蹈|跆拳道|空手道|武道|道場|拳館|Muay Thai|'
    r'GREEN@|green@|綠在|體育館|体育馆|Sports Centre|Gymnasium|街市|公園|公园|屋邨|Estate|'
    r'水塘|公廁|遊樂場|Job Centre|Civic Centre|劇院|Theatre|Cinemas|'
    r'包车|包車|Transportation|Employment Agency|僱傭|招聘|Now TV|'
    r'沐足|足療|足浴|養生館|養生棧|養和堂|'
    r'China Unicom|China Shipping|Maersk|Coca-Cola|Kraft Foods|Mead Johnson|'
    r'Gas Company|PCCW|Tait \(Hk\)|Boaz|Promised Land|House Of Grace|Dickson Yoga',
    re.I,
)


# 特征词宽泛命中、但逐条人工确认是实业、必须保留的精确名（解码小写后比对）。
V3_KEEP_EXACT = {
    'u-banquet (lee theatre plaza)',
    'the sky bar ( lee theatre plaza)',
    'san xi lou (lee theatre)',
    'bimdance limited',
    'inversion fitness equipment and supplies',
    '菜鮮生街市',
    '23theatre廿叄影視工程 - 電視影音專門店',
    '鴻星國際發展有限公司 新鮮肉類批發 街市',
    '舊街市五仔記',
}


def v3_residual(name):
    n = norm(name)
    if n in V3_KEEP_EXACT:
        return None
    return '第三轮特征残留' if V3_STRONG.search(n) else None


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

    # 1) 按行号剔除，先校验名字关键词
    idx = {}
    for ln, kw in V3_REMOVE:
        idx.setdefault(ln, []).append(kw)
    removed, removed_clash, kept = [], [], []
    for i, r in enumerate(rows, 1):
        if i in idx:
            nm = norm(r.get('公司名稱', ''))
            bad_kw = [kw for kw in idx[i] if kw.lower() not in nm]
            if bad_kw:
                print('[行号校验失败] 第%d行 实际=%s 期望关键词=%s' % (i, nm, bad_kw))
                sys.exit(4)
            why = '第三轮人工判定 / ' + '/'.join(idx[i])
            removed.append((i, r, why))
        elif phone8(r.get('電話', '')) in hist:
            removed_clash.append((i, r, '撞已交付历史号'))
        else:
            kept.append(r)
    print('剔除 %d (第三轮人工) + %d (撞已交付) | 保留 %d' % (
        len(removed), len(removed_clash), len(kept)))
    for i, r, why in removed[:15]:
        print('  剔 %d | %s | %s' % (i, norm(r.get('公司名稱', '')), why))
    if len(removed) > 15:
        print('  ... 其余 %d 条见留档' % (len(removed) - 15))

    need = TARGET - len(kept)
    print('需补 %d 条' % need)

    sup = build_suppression()
    seen_p = {phone8(r.get('電話', '')) for r in kept}
    seen_n = {company_key(r.get('公司名稱', '')) for r in kept
              if len(company_key(r.get('公司名稱', ''))) >= 3}
    bad_p = {phone8(r.get('電話', '')) for _, r, _ in removed + removed_clash}
    bad_n = {norm(r.get('公司名稱', '')) for _, r, _ in removed + removed_clash}

    # 2) 干净源补量
    # SAFE_CAT 类别已榨干；补入"商贸服务"大杂烩类别以补足缺口，
    # 但该类别脏数据多，后面叠加 v3_residual + sensitive_hit + classify + 人工读清单四道关。
    EXT_CAT = SAFE_CAT | {'商贸服务', '设计服务', '美容美发', '专业服务'}
    pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
    cand = [r for r in pool
            if (r.get('數據源') or '').strip() in CLEAN_SRC
            and (r.get('類別') or '').strip() in EXT_CAT
            and not BAD_NAME.search(r.get('公司名稱', ''))
            and not v3_residual(r.get('公司名稱', ''))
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
    for r in (added if args.show_all else added[:8]):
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
            bad['第二轮人工残留'] += 1
            continue
        if v3_residual(r.get('公司名稱', '')):
            bad['第三轮特征残留'] += 1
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
    stamp = '20261202_10000_pre_human3'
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
    print('剔除留档 -> human_review3_removed_20261202.csv (%d 条)' % (
        len(removed) + len(removed_clash)))


if __name__ == '__main__':
    main()
