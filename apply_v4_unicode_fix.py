# -*- coding: utf-8 -*-
"""第四轮补漏：解码 \\uXXXX 公司名 + 剔解码后暴露的上市公司/连锁 + 补量 + 终检。

背景：东港城 34 条公司名以字面 \\uXXXX 存储，历次中文敏感词规则全部失效。
解码后逐条人工判定：22 条非实业剔除，12 条餐厅/零售实业保留并写成正常中文。

用法：
  python -X utf8 apply_v4_unicode_fix.py --dry-run [--show-all]
  python -X utf8 apply_v4_unicode_fix.py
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
from _v4_remove_list import hit_reason
from _v4_unicode_fix_data import decode_name, BAD_DECODED
from apply_human_review3_20261202 import v3_residual
from _v3_added_bad import is_added_bad
from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history
from apply_human_review4_20261202 import load_removed_names

CURRENT = os.path.join(OUT, '20261202_10000.xlsx')
POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
AUDIT = os.path.join(OUT, 'unicode_fix_removed_20261202.csv')
TARGET = 10000

# Opendi「商贸服务」这一段实际是会计师/专业服务目录：名字多为「人名 & co」，
# 通用 BAD_NAME 抓不到缩写 acctnts / c p a。逐条人工读过这批 24 条，全部剔除。
PRO_BLOCK = re.compile(
    r'certified public|acctnts|accountants?|\bc\s*p\s*a\b|auditor|taxation|'
    r'bookkeep|consultants?|\bexecutive\b|\bmgt\b|& associates|&\s*(?:co|company)\b',
    re.I,
)
BLOCK_24 = {
    'andrew c mak & co certified public acctnts', 'achieve mgt ltd',
    'adrian k c li & co', 'alan chan & co certified public acctnts',
    'alcott k p liu & co', 'alexander c s lee & associates',
    'alice choi & co', 'angus ho & company', 'annie chiu & co',
    'anthony c c kam & co', 'anthony k s cheng & co',
    'anthony s l chiang & co', 'arthur andersen & co',
    'bdo mccabe lo & co', 'benny to & co',
    'berfield (executive) consultants ltd', 'burton ng & co',
    'but do yeung c p a limited', 'c & d co', 'c c yu & co',
    'c c yuen & co', 'c f li & co',
    'c h chan & co certified public acctnts', 'c m sin & co',
    # 实业优先级清单里人工挑出的两条：集团字号含糊 / 店名含糊
    'china logistics group ltd', 'nepresso club',
}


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
    removed_names |= BAD_DECODED
    removed_names |= BLOCK_24

    # 1) 解码全部公司名，剔解码后暴露的问题条目
    kept, removed = [], []
    dec_cnt = 0
    seen_key = set()
    for i, r in enumerate(rows, 1):
        raw = r.get('公司名稱', '')
        nm = decode_name(raw)
        if nm != raw:
            dec_cnt += 1
            r = dict(r)
            r['公司名稱'] = nm
        if norm(nm) in BAD_DECODED:
            removed.append((i, r, '解码后人工判定 / 上市公司或连锁非实业'))
            continue
        # 乱码期间中文同名去重也失效：解码后同一商铺两条不同电话，按上司规则只留 1 条
        k = company_key(nm)
        if k and len(k) >= 3 and k in seen_key:
            removed.append((i, r, '解码后暴露同名多号 / 同公司多号码只算1条'))
            continue
        if k and len(k) >= 3:
            seen_key.add(k)
        kept.append(r)
    print('解码 %d 条 | 剔除 %d | 保留 %d' % (dec_cnt, len(removed), len(kept)))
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

    # 2) 干净源补量（Overture 与备份池不进候选）
    EXT_CAT = {'商貿服务', '商贸服务', '专业服务', '美容美发', '设计服务',
               '制造', '制造维修', '贸易', '电子机电', '建筑工程',
               '服装纺织', '珠宝首饰', '物流运输', '印刷包装', '餐饮食品'}
    pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
    cand = [r for r in pool
            if (r.get('數據源') or '').strip() in CLEAN_SRC
            and (r.get('類別') or '').strip() in EXT_CAT
            and not BAD_NAME.search(decode_name(r.get('公司名稱', '')))
            and not PRO_BLOCK.search(decode_name(r.get('公司名稱', '')))
            and not v3_residual(r.get('公司名稱', ''))
            and not is_added_bad(r.get('公司名稱', ''))
            and not hit_reason(r.get('公司名稱', ''))
            and norm(decode_name(r.get('公司名稱', ''))) not in removed_names
            and phone8(r.get('電話', '')) not in seen_p
            and phone8(r.get('電話', '')) not in hist
            and phone8(r.get('電話', '')) not in bad_p]
    # 实业类别优先：「商贸服务/设计服务」里混着会计师行、广告公关、顾问公司，
    # 人工逐条读过确认不能补；先取制造/珠宝/贸易/建筑/餐饮等正向实业类别。
    GOOD_CAT = {'制造', '制造维修', '贸易', '电子机电', '建筑工程',
                '服装纺织', '珠宝首饰', '物流运输', '印刷包装', '餐饮食品'}
    cand.sort(key=lambda r: 0 if (r.get('類別') or '').strip() in GOOD_CAT else 1)
    print('干净源候选(粗筛) %d 条 | 实业优先已排序' % len(cand))

    added, skip_cnt = [], Counter()
    for r in cand:
        if len(added) >= need:
            break
        name = decode_name(r.get('公司名稱', ''))
        if PRO_BLOCK.search(name):
            skip_cnt['会计专业服务'] += 1
            continue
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
        r = dict(r)
        r['公司名稱'] = name
        added.append(r)
        seen_p.add(phone8(r.get('電話', '')))
        k = company_key(name)
        if k and len(k) >= 3:
            seen_n.add(k)
    print('补入 %d | 跳过 %s' % (len(added), dict(skip_cnt)))
    print('补入源分布 %s' % dict(Counter((r.get('數據源') or '').strip() for r in added)))
    print('补入清单%s:' % ('(全部)' if args.show_all else '(前15)'))
    for r in (added if args.show_all else added[:15]):
        print('  %s | %s | %s' % ((r.get('類別') or '').strip(),
                                  norm(r.get('公司名稱', '')), (r.get('數據源') or '').strip()))

    final = kept + added
    if len(added) < need:
        print('[补量不足] 缺 %d 条, 不写盘' % (need - len(added)))
        sys.exit(2)

    # 3) 全量终检：解码后公司名重新过所有尺子
    print('\n===== 全量终检 =====')
    cp, cn, bad = set(), set(), Counter()
    for r in final:
        nm = r.get('公司名稱', '')
        if '\\u' in nm:
            bad['unicode转义残留'] += 1
            continue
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
            if hit[0] == 'R2同名多号':
                print('  [R2调试] %s | key=%s' % (nm, hit[1]))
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
    stamp = '20261202_10000_pre_unicode_fix'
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
        w.writerow(['原行号', '解码后公司名', '電話', '判定原因', '來源鏈接'])
        for i, r, why in removed:
            w.writerow([i, norm(r.get('公司名稱', '')), r.get('電話', ''),
                        why, r.get('來源鏈接', '')])
    os.replace(t, AUDIT)
    print('\n覆盖写出 -> 20261202_10000.xlsx/.csv')
    print('留档 -> unicode_fix_removed_20261202.csv (%d 条)' % len(removed))


if __name__ == '__main__':
    main()
