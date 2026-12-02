# -*- coding: utf-8 -*-
"""第三轮补入复核收尾：按公司名剔除补入中的问题条目 + 补等量干净条目 + 终检 + 覆盖。"""
import argparse, csv, os, shutil, sys
from collections import Counter
sys.stdout = __import__('io').TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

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
from _v3_added_bad import is_added_bad
from apply_human_review3_20261202 import v3_residual
from apply_human_review2_20261202 import CLEAN_SRC, BAD_NAME, load_history
from _v3_remove_list import V3_REMOVE

# 所有第三轮及补入复核被剔过的公司名，补量时一律不再补回
REMOVED_NAMES = set()
for _audit in ('human_review3_removed_20261202.csv',
               'human_review3_added_fix_20261202.csv'):
    _p = os.path.join(OUT, _audit)
    if os.path.exists(_p):
        for _r in csv.DictReader(open(_p, encoding='utf-8-sig')):
            REMOVED_NAMES.add(norm(_r.get('公司名稱', '')))
# 繁简写法登记的也被剔名（如养和堂简体, BAD_NAME 只有繁体'養和'）
REMOVED_NAMES.add(norm('养和堂 (观塘)'))

CURRENT = os.path.join(OUT, '20261202_10000.xlsx')
POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
AUDIT = os.path.join(OUT, 'human_review3_added_fix_20261202.csv')
TARGET = 10000

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_args()
    ok, issues = boss_rules.audit()
    if not ok:
        print('[规则自检失败]', issues); sys.exit(3)
    print('[规则自检] 全绿')

    head, rows = read_xlsx(CURRENT)
    hist = load_history()
    kept, removed = [], []
    for i, r in enumerate(rows, 1):
        if is_added_bad(r.get('公司名稱', '')):
            removed.append((i, r))
        else:
            kept.append(r)
    print('当前 %d | 剔除 %d | 保留 %d' % (len(rows), len(removed), len(kept)))
    for i, r in removed:
        print('  剔 %d | %s' % (i, norm(r.get('公司名稱', ''))))
    need = TARGET - len(kept)
    print('需补 %d' % need)

    sup = build_suppression()
    seen_p = {phone8(r.get('電話','')) for r in kept}
    seen_n = {company_key(r.get('公司名稱','')) for r in kept if len(company_key(r.get('公司名稱','')))>=3}
    bad_p = {phone8(r.get('電話','')) for _, r in removed}
    bad_n = {norm(r.get('公司名稱','')) for _, r in removed}

    EXT_CAT = {'商貿服务','商贸服务','专业服务','美容美发','设计服务',
               '制造','制造维修','贸易','电子机电','建筑工程',
               '服装纺织','珠宝首饰','物流运输','印刷包装','餐饮食品'}
    pool = list(csv.DictReader(open(POOL, encoding='utf-8-sig')))
    cand = [r for r in pool
            if (r.get('數據源') or '').strip() in CLEAN_SRC
            and (r.get('類別') or '').strip() in EXT_CAT
            and not BAD_NAME.search(r.get('公司名稱',''))
            and not v3_residual(r.get('公司名稱',''))
            and not is_added_bad(r.get('公司名稱',''))
            and norm(r.get('公司名稱','')) not in REMOVED_NAMES
            and phone8(r.get('電話','')) not in seen_p
            and phone8(r.get('電話','')) not in hist
            and phone8(r.get('電話','')) not in bad_p
            and norm(r.get('公司名稱','')) not in bad_n]
    print('候选 %d' % len(cand))
    added, skip = [], Counter()
    for r in cand:
        if len(added) >= need: break
        name = r.get('公司名稱','')
        if bad_reason(name): skip['第二轮人工残留']+=1; continue
        if v3_residual(name): skip['第三轮特征残留']+=1; continue
        if is_added_bad(name): skip['补入复核残留']+=1; continue
        if norm(name) in REMOVED_NAMES: skip['历史被剔名']+=1; continue
        why = sensitive_hit(name, r.get('類別',''))
        if why: skip['敏感']+=1; continue
        hit = classify(r, seen_p, seen_n, sup)
        if hit: skip['硬规则']+=1; continue
        added.append(r)
        seen_p.add(phone8(r.get('電話','')))
        k = company_key(name)
        if k and len(k)>=3: seen_n.add(k)
    print('补入 %d | 跳过 %s' % (len(added), dict(skip)))
    for r in added:
        print('  补 %s | %s' % ((r.get('類別') or '').strip(), norm(r.get('公司名稱',''))))
    final = kept + added
    if len(added) < need:
        print('[补量不足] 不写盘'); sys.exit(2)

    print('\n===== 终检 =====')
    cp, cn, bad = set(), set(), Counter()
    for r in final:
        if bad_reason(r.get('公司名稱','')): bad['第二轮人工残留']+=1; continue
        if v3_residual(r.get('公司名稱','')): bad['第三轮特征残留']+=1; continue
        if is_added_bad(r.get('公司名稱','')): bad['补入复核残留']+=1; continue
        if norm(r.get('公司名稱','')) in REMOVED_NAMES: bad['历史被剔名']+=1; continue
        if sensitive_hit(r.get('公司名稱',''), r.get('類別','')): bad['敏感']+=1; continue
        hit = classify(r, cp, cn, sup)
        if hit: bad[hit[0]]+=1; continue
        cp.add(phone8(r.get('電話','')))
        k = company_key(r.get('公司名稱',''))
        if k and len(k)>=3: cn.add(k)
    print('违规 %d %s' % (sum(bad.values()), dict(bad)))
    phones = [phone8(r.get('電話','')) for r in final]
    clash = sum(1 for p in phones if p in hist)
    print('唯一号 %d/%d | 空号 %d | 撞已交付 %d' % (
        len(set(phones)), len(phones), sum(1 for p in phones if not p), clash))
    if bad or clash or len(set(phones))!=len(phones) or len(final)!=TARGET:
        print('[终检未过] 不写盘'); sys.exit(2)
    if args.dry_run:
        print('[dry-run] 未写盘'); return

    os.makedirs(BACKUP_DIR, exist_ok=True)
    for ext in ('xlsx','csv'):
        src = os.path.join(OUT, '20261202_10000.'+ext)
        dst = os.path.join(BACKUP_DIR, '20261202_10000_pre_addfix.'+ext)
        if not os.path.exists(dst): shutil.copy2(src, dst)
    csv_path = os.path.join(OUT, '20261202_10000.csv')
    tmp = csv_path+'.tmp'
    with open(tmp,'w',encoding='utf-8-sig',newline='') as f:
        w = csv.DictWriter(f, fieldnames=head, extrasaction='ignore'); w.writeheader(); w.writerows(final)
    os.replace(tmp, csv_path)
    write_xlsx(os.path.join(OUT,'20261202_10000.xlsx'), head, final)
    t = AUDIT+'.tmp'
    with open(t,'w',encoding='utf-8-sig',newline='') as f:
        w = csv.writer(f); w.writerow(['原行号','公司名稱','電話','來源鏈接'])
        for i,r in removed: w.writerow([i, norm(r.get('公司名稱','')), r.get('電話',''), r.get('來源鏈接','')])
    os.replace(t, AUDIT)
    print('\n覆盖写出完成 | 留档 %d 条' % len(removed))

if __name__ == '__main__':
    main()
