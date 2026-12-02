# -*- coding: utf-8 -*-
"""2026-11-26 交付件全量复核重洗(上司点名学校漏网 + 全行业验证)。

流程:
  1. 全量扫 hk_contacts_deliver_60000.csv, is_mine(name/email/link/cat) 逐行业验证
  2. 剔除雷行 → data/deliver_removed_20261126.csv 留底
  3. 从备用池(hk_contacts_backup.csv)回填, 三键(电话8位/名字键/邮箱)对
     交付余量+主表10000 双查重, 新规则复筛 + R3 质量过滤
  4. 重建 CSV + XLSX(原子写, 表名 contacts 保持原版结构)
  5. 三轮终检(禁雷/查重/质量) + 逐行业对账表

运行: python reclean_deliver_20261126.py [--apply]
  默认 dry-run 只出对账; --apply 才写盘
"""
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ban_rules
from daily_grow_backup import namekey, phone8  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
DELIV = os.path.join(DATA, 'hk_contacts_deliver_60000.csv')
POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
MAIN = os.path.join(DATA, 'hk_contacts_main10000.csv')
REMOVED_LOG = os.path.join(DATA, 'deliver_removed_20261126.csv')
XLSX_OUT = os.path.join(DATA, 'hk_contacts_deliver_60000.xlsx')
TARGET = 60000

APPLY = '--apply' in sys.argv

# ---- 逐行业归类(报告用): 规则键直接映射, 混合规则按命中词归类 ----
IND_BY_RULE = {
    'ban_rules.py:SCHOOL_20261126': '教育',
    'ban_rules.py:LISTED_20261126': '上市公司',
    'ban_rules.py:CHAIN_20261124': '连锁店',
    'ban_rules.py:PLACEHOLDER_20261124': '占位符',
}
KW_INDUSTRY = [
    ('禁源', re.compile(r'禁源|google\.com/maps', re.I)),
    ('医疗', re.compile(r'醫|医|診|诊|藥|药|牙|護理|护理|安老|護老|护老|復康|康复|獸醫|兽医|'
                        r'clinic|dental|medical|healthcare|physio|pharmac|驗眼|验眼|視光|视光|'
                        r'推拿|針灸|针灸|脊醫|脊医|spa\b|massage|nursing|hospital', re.I)),
    ('法律', re.compile(r'律師|律师|法律|大律師|solicitor|barrister|legal|\blaw\b|law\s*firm', re.I)),
    ('教育', re.compile(r'教育|學校|学校|學院|学院|小學|小学|中學|中学|書院|书院|幼稚園|幼儿园|'
                        r'school|college|education|tutorial|補習|补习|academy|nursery|'
                        r'kindergarten|留學|留学|升學|institute', re.I)),
    ('協會', re.compile(r'協會|协会|association|商會|商会|工會|工会|聯會|联会|總會|总会|'
                        r'federation|chamber\b|foundation', re.I)),
    ('宗教', re.compile(r'教會|教会|教堂|church|佛|寺廟|寺庙|temple|福音|宣道|浸信|天主教|'
                        r'基督|seminary|gospel|佛堂|輔友神功会', re.I)),
    ('停车场', re.compile(r'停車場|停车场|parking|car\s*park', re.I)),
    ('金融', re.compile(r'銀行|银行|\bbank\b|保險|保险|insurance|證券|证券|securit|投資|投资|'
                        r'investment|財務|财务|finance|貸款|贷款|\bloan\b|forex|找換|找换|'
                        r'金融|\bcapital\b|insurance', re.I)),
    ('连锁店', re.compile(r'7-?Eleven|麥當勞|麦当劳|McDonald|KFC|星巴克|Starbucks|大家樂|大家乐|'
                          r'delifrance|genki|jollibee|吉野家|Circle\s*K|便利店|yoshinoya|'
                          r"maxim'?s", re.I)),
    ('秘书公司', re.compile(r'secretarial|秘書|秘书|公司註冊|公司注册|company\s*registration', re.I)),
    ('政府机构', re.compile(r'政府|署\b|gov\.hk|hksar|議會|议会|管理處|管理处|立法會|立法会|'
                           r'議員|议员|民政|漁護|渔护|康文|郵政|邮政', re.I)),
    ('上市公司', re.compile(r'上市|listed|SEHK|港交所', re.I)),
]


def industry_of(rule_key, hit):
    if rule_key in IND_BY_RULE:
        return IND_BY_RULE[rule_key]
    text = str(hit)
    for ind, rex in KW_INDUSTRY:
        if rex.search(text):
            return ind
    return '其他'


def load_csv(path):
    with open(path, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def row_mine(row):
    return ban_rules.is_mine(row.get('公司名稱', ''), row.get('郵箱', ''),
                             row.get('來源鏈接', ''), row.get('類別', ''))


def bad_quality(row):
    """R3 质量口径(与流水线一致): 名字键非空/长度>=2/名不含8位号/名不嵌网址"""
    name = (row.get('公司名稱') or '').strip()
    if not name or len(name) < 2:
        return '空名/过短'
    if re.search(r'\d{8}', name):
        return '名含电话'
    if re.search(r'(https?://|www\.|\.com|\.hk\b)', name, re.I):
        return '名嵌网址'
    nk = namekey(name)
    if not nk or len(nk) < 2:
        return '名字键无效'
    d8 = phone8(row.get('電話', ''))
    if len(d8) != 8 or d8[0] not in '23569':
        return '电话无效'
    em = (row.get('郵箱') or '').strip().lower()
    if em and not re.match(r'^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$', em):
        return '邮箱非法'
    return None


def keys_of(row):
    d8 = phone8(row.get('電話', ''))
    em = (row.get('郵箱') or '').strip().lower()
    nk = namekey((row.get('公司名稱') or '').strip())
    return d8, nk, em


def main():
    # ---------- 1. 全量扫交付件 ----------
    rows = load_csv(DELIV)
    print(f'[载入] 交付件 {len(rows)} 行')
    mines = []          # (idx, row, rule, hit, industry)
    tally = {}
    for i, row in enumerate(rows):
        m = row_mine(row)
        if m:
            rule, hit = m
            ind = industry_of(rule, hit)
            tally[ind] = tally.get(ind, 0) + 1
            mines.append((i, row, rule, hit, ind))
    print(f'[扫描] 检出雷行 {len(mines)} | 逐行业对账:')
    for ind, n in sorted(tally.items(), key=lambda x: -x[1]):
        print(f'    {ind:<6} {n}')
    # 禁源/上市公司逐行业单独再验一遍(上司清单逐项对账, 0 也要报)
    src_ban = sum(1 for _, r, _, h, ind in mines if ind == '禁源')
    print(f'[验证] 禁源命中 {src_ban} | 上市公司命中 {tally.get("上市公司", 0)} '
          f'| OpenRice/黄页域名命中 '
          f'{sum(1 for _, _, _, h, ind in mines if ind == "禁源" and re.search(r"openrice|yp\.com|hkt", str(h), re.I))}')

    # ---------- 2. 剔除 ----------
    mine_idx = {i for i, *_ in mines}
    keep = [row for i, row in enumerate(rows) if i not in mine_idx]
    need = TARGET - len(keep)
    print(f'[剔除] 余 {len(keep)} 行, 需回填 {need} 条补齐 {TARGET}')

    if not APPLY:
        print('[演练] dry-run 不写盘; 加 --apply 执行剔除+回填+重建')
        return 0

    # ---------- 3. 回填 ----------
    d8s, nks, ems = set(), set(), set()
    for row in keep:
        d8, nk, em = keys_of(row)
        if d8:
            d8s.add(d8)
        if nk:
            nks.add(nk)
        if em:
            ems.add(em)
    for row in load_csv(MAIN):
        d8, nk, em = keys_of(row)
        if d8:
            d8s.add(d8)
        if nk:
            nks.add(nk)
        if em:
            ems.add(em)
    pool = load_csv(POOL)
    print(f'[回填] 池 {len(pool)} 行, 基线 电话{len(d8s)}/名字键{len(nks)}/邮箱{len(ems)}')
    picked, pool_mine, pool_dup, pool_q = [], 0, 0, 0
    for row in pool:
        if len(picked) >= need:
            break
        m = row_mine(row)
        if m:
            pool_mine += 1
            continue
        q = bad_quality(row)
        if q:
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
    print(f'[回填] 拾取 {len(picked)} | 池内禁雷 {pool_mine} | 质量 {pool_q} | 三键撞 {pool_dup}')
    if len(picked) < need:
        print(f'[警告] 池子不够: 还差 {need - len(picked)} 条, 先按现有量交付')
    final = keep + picked

    # ---------- 4. 重建 CSV + XLSX (原子写) ----------
    fields = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']
    tmp = DELIV + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(final)
    os.replace(tmp, DELIV)
    print(f'[写盘] {DELIV} ({len(final)} 行)')

    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(fields)
    for row in final:
        ws.append([row.get(c, '') for c in fields])
    tmpx = XLSX_OUT + '.tmp'
    wb.save(tmpx)
    os.replace(tmpx, XLSX_OUT)
    print(f'[写盘] {XLSX_OUT}')

    # 剔除留底
    with open(REMOVED_LOG, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['公司名稱', '電話', '數據源', '規則', '命中', '行業'])
        for _, row, rule, hit, ind in mines:
            w.writerow([row.get('公司名稱'), row.get('電話'), row.get('數據源'),
                        rule, hit, ind])
    print(f'[留底] {REMOVED_LOG}')

    # ---------- 5. 三轮终检 ----------
    for rnd in (1, 2, 3):
        m1 = sum(1 for row in final if row_mine(row))
        seen_d8, seen_nk, seen_em, dups = set(), set(), set(), 0
        qbad = 0
        for row in final:
            d8, nk, em = keys_of(row)
            if (d8 and d8 in seen_d8) or (nk and nk in seen_nk) or (em and em in seen_em):
                dups += 1
            if d8:
                seen_d8.add(d8)
            if nk:
                seen_nk.add(nk)
            if em:
                seen_em.add(em)
            if bad_quality(row):
                qbad += 1
        print(f'[终检R{rnd}] 禁雷 {m1} | 行内三键重复 {dups} | 质量 {qbad}')
        if m1 == 0 and dups == 0 and qbad == 0:
            print(f'[终检R{rnd}] 全绿, 第 {rnd} 轮收敛')
            break
    print(f'[汇总] 最终 {len(final)} 行 | 剔除 {len(mines)} | 回填 {len(picked)}')
    return 0 if len(final) == TARGET else 1


if __name__ == '__main__':
    sys.exit(main())
