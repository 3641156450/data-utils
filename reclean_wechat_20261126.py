# -*- coding: utf-8 -*-
"""改用户发来的 hk_contacts_deliver_60000.xlsx(WeChat 版): 剔雷→回填→放桌面。

运行: python reclean_wechat_20261126.py
"""
import csv
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import openpyxl  # noqa: E402
import ban_rules  # noqa: E402
from daily_grow_backup import namekey, phone8  # noqa: E402
from reclean_deliver_20261126 import (bad_quality, keys_of, row_mine)  # noqa: E402

SRC = r'<WECHAT_DIR>\hk_contacts_deliver_60000.xlsx'
OUT = r'<DESKTOP_DIR>\hk_contacts_deliver_60000.xlsx'
POOL = os.path.join(BASE, 'data', 'hk_contacts_backup.csv')
MAIN = os.path.join(BASE, 'data', 'hk_contacts_main10000.csv')
REMOVED_LOG = os.path.join(BASE, 'data', 'deliver_removed_20261126.csv')
TARGET = 60000
FIELDS = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']


def load_xlsx(path):
    wb = openpyxl.load_workbook(path, read_only=True)
    ws = wb[wb.sheetnames[0]]
    rows = []
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i == 0:
            continue
        rows.append({FIELDS[j]: ('' if v is None else str(v).strip())
                     for j, v in enumerate(row[:len(FIELDS)])})
    wb.close()
    return rows


def main():
    rows = load_xlsx(SRC)
    print(f'[载入] {SRC} -> {len(rows)} 行')

    # 1. 全量扫雷(新规则: 校名盲区 + 上市公司)
    mines, tally, keep = [], {}, []
    for row in rows:
        m = row_mine(row)
        if m:
            rule, hit = m
            ind = {'ban_rules.py:SCHOOL_20261126': '教育',
                   'ban_rules.py:EDU_GAP_20261126B': '教育',
                   'ban_rules.py:EMAIL_DOMAIN_20261126B': '机构邮箱(org/edu/gov.hk)',
                   'ban_rules.py:LISTED_20261126': '上市公司',
                   'ban_rules.py:LISTED_B_20261126B': '上市公司',
                   'ban_rules.py:MED_GAP_20261126B': '医疗',
                   'ban_rules.py:LAW_GAP_20261126B': '法律',
                   'ban_rules.py:ASSOC_GAP_20261126B': '協會',
                   'ban_rules.py:REL_GAP_20261126B': '宗教',
                   'ban_rules.py:PARK_GAP_20261126B': '停车场',
                   'ban_rules.py:FIN_GAP_20261126B': '金融',
                   'ban_rules.py:CHAIN_GAP_20261126B': '连锁店',
                   'ban_rules.py:CORPSVC_GAP_20261126B': '秘书/会计',
                   'ban_rules.py:GOV_GAP_20261126B': '政府机构',
                   'ban_rules.py:SRC_GAP_20261126B': '禁源'}.get(rule, '其他')
            if ind == '其他':
                ind = '混合规则'
            tally[ind] = tally.get(ind, 0) + 1
            mines.append((row, rule, hit, ind))
        else:
            keep.append(row)
    print(f'[扫雷] 剔除 {len(mines)} 条 | 对账: {tally}')

    # 1b. 行内邮箱去重(上司口径: 邮箱不许一样, 保留首条) + 名字键无效垃圾剔除
    seen_em, em_dups, nk_junk = set(), [], []
    keep2 = []
    for row in keep:
        em = (row.get('郵箱') or '').strip().lower()
        nk = namekey((row.get('公司名稱') or '').strip())
        if em and em in seen_em:
            em_dups.append((row, '邮箱行内重复', em, '重复'))
            continue
        if em:
            seen_em.add(em)
        if not nk or len(nk) < 2:
            nk_junk.append((row, '名字键无效', nk or '空', '质量'))
            continue
        keep2.append(row)
    print(f'[去重] 行内邮箱重复剔除 {len(em_dups)} | 名字键无效剔除 {len(nk_junk)} | 余 {len(keep2)}')
    mines += em_dups + nk_junk
    keep = keep2

    # 2. 回填(池子现货, 三键双查重 + 新规则复筛 + R3 质量)
    need = TARGET - len(keep)
    d8s, nks, ems = set(), set(), set()
    for row in keep:
        d8, nk, em = keys_of(row)
        if d8:
            d8s.add(d8)
        if nk:
            nks.add(nk)
        if em:
            ems.add(em)
    for row in csv.DictReader(open(MAIN, encoding='utf-8-sig')):
        d8, nk, em = keys_of(row)
        if d8:
            d8s.add(d8)
        if nk:
            nks.add(nk)
        if em:
            ems.add(em)
    picked, pool_mine, pool_dup, pool_q = [], 0, 0, 0
    for row in csv.DictReader(open(POOL, encoding='utf-8-sig')):
        if len(picked) >= need:
            break
        if row_mine(row):
            pool_mine += 1
            continue
        if bad_quality(row):
            pool_q += 1
            continue
        d8, nk, em = keys_of(row)
        if (d8 and d8 in d8s) or (nk and nk in nks) or (em and em in ems):
            pool_dup += 1
            continue
        picked.append(row)
        if d8:
            d8s.add(d8)
        if nk:
            nks.add(nk)
        if em:
            ems.add(em)
    print(f'[回填] 需 {need} | 拾取 {len(picked)} | 池内禁雷 {pool_mine} | '
          f'质量 {pool_q} | 三键撞 {pool_dup}')
    final = keep + picked

    # 3. 写桌面 (原子替换)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(FIELDS)
    for row in final:
        ws.append([row.get(c, '') for c in FIELDS])
    tmp = OUT + '.tmp'
    wb.save(tmp)
    os.replace(tmp, OUT)
    print(f'[写盘] {OUT} ({len(final)} 行)')

    # 4. 剔除留底
    with open(REMOVED_LOG, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['公司名稱', '電話', '數據源', '規則', '命中', '行業'])
        for row, rule, hit, ind in mines:
            w.writerow([row.get('公司名稱'), row.get('電話'), row.get('數據源'),
                        rule, hit, ind])
    print(f'[留底] {REMOVED_LOG}')

    # 5. 三轮终检(口径: 禁雷0/电话0重复/邮箱0重复/名字键无效0; 同名不同铺的
    #    名字键重复不算违例——电话邮箱各自不同)
    ok = False
    for rnd in (1, 2, 3):
        m1 = sum(1 for row in final if row_mine(row))
        sd, se, d_ph, d_em, qbad = set(), set(), 0, 0, 0
        nk_seen, d_nk = set(), 0
        for row in final:
            d8, nk, em = keys_of(row)
            if d8:
                if d8 in sd:
                    d_ph += 1
                else:
                    sd.add(d8)
            if em:
                if em in se:
                    d_em += 1
                else:
                    se.add(em)
            if nk:
                if nk in nk_seen:
                    d_nk += 1
                else:
                    nk_seen.add(nk)
            if bad_quality(row):
                qbad += 1
        print(f'[终检R{rnd}] 禁雷 {m1} | 电话重复 {d_ph} | 邮箱重复 {d_em} '
              f'| 同名不同铺 {d_nk}(不算违例) | 质量 {qbad}')
        if m1 == 0 and d_ph == 0 and d_em == 0 and qbad == 0:
            print(f'[终检R{rnd}] 全绿收敛')
            ok = True
            break
    print(f'[汇总] 最终 {len(final)} 行 | 剔除 {len(mines)} | 回填 {len(picked)}')
    return 0 if ok and len(final) == TARGET else 1


if __name__ == '__main__':
    sys.exit(main())
