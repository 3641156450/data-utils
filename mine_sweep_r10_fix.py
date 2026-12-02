# -*- coding: utf-8 -*-
"""
mine_sweep_r10_fix.py — 第 10 轮修复
1. 清空污染/占位邮箱(georgecao63@163.net 挂774家等8组) — 保留条目, 邮箱置空
2. 删电信巨头条目(香港寬頻/HGC和黄系/寬頻報價王)
3. 清洗 PDF 字段粘连超长名(Business Name ... / 業務出品: ... / Fellow Members ...)
4. 删全同数字假号
用法: python mine_sweep_r10_fix.py
"""
import csv
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

BAD_MAILS = {
    'georgecao63@163.net', 'a@b.c', 'enquiry@aim.hk', 'enquiry@abchk.com',
    'renigade@mediaone.net', 'donate@opencart.com', 'enquiry@company.com.hk',
    'inquiry@cash.com.hk',
}
# 字段粘连标签清洗
LABEL_RE = re.compile(
    r'\s*Business Name\s*|\s*Business Genre.*$|\s*Member List.*$|\s*Long Business.*$|'
    r'\s*Fellow Members\s*|\s*Company Name\s*|\s*Trade Contact\s*|\s*Members\s*$', re.I)
SPLIT_AT = re.compile(r'\s*業務出品.*$|\s*/\s*Kam Feng.*$|Best Baby Shower Gifts.*$')


def clean_name(name):
    n = name
    # 截取粘连点
    for pat in (r'\s*業務出品.*$', r'\s*-\s*Best Baby Shower Gifts.*$', r'\s*/\s*Kam Feng Rubber.*$'):
        n = re.sub(pat, '', n)
    # 去掉解析标签词(保留真正的公司名部分)
    m = re.match(r'^Business Name\s+(.+?)\s+Business Genre', n, re.I)
    if m:
        n = m.group(1)
    n = re.sub(r'^Fellow Members\s+Company Name\s+Trade Contact\s+', '', n, flags=re.I)
    n = re.sub(r'^Members\s+Company Name\s+Trade Contact\s+', '', n, flags=re.I)
    return n.strip()


def nk(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())


def write_out(rows_, xp, cp):
    with open(cp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=HEAD)
        w.writeheader()
        for r in rows_:
            w.writerow({k: r[k] for k in HEAD})
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(HEAD)
    for r in rows_:
        ws.append([r[k] for k in HEAD])
    wb.save(xp)


main = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_main10000.csv'), encoding='utf-8-sig')))
bak = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_backup.csv'), encoding='utf-8-sig')))

# 1) 清空坏邮箱
cleared = 0
for pool in (main, bak):
    for r in pool:
        if r['郵箱'].strip().lower() in BAD_MAILS:
            r['郵箱'] = ''
            cleared += 1
print(f'清空污染邮箱: {cleared} 条')

# 2) 删电信巨头/比价平台
DROP_NAME = re.compile(r'香港寬頻|香港宽带|寬頻報價王|宽带报价王|HGC\s*和記寬頻|HGC\s*和记寬頻|HGC\s*和记宽频', re.I)
drops = [(r['公司名稱'], r['電話']) for pool in (main, bak) for r in pool if DROP_NAME.search(r['公司名稱'])]
for n, p in drops:
    print(f'  删: [{n[:35]}] {p}')
main = [r for r in main if (r['公司名稱'], r['電話']) not in set(drops)]
bak = [r for r in bak if (r['公司名稱'], r['電話']) not in set(drops)]

# 3) 清洗超长粘连名
fixed = 0
for pool in (main, bak):
    for r in pool:
        letters = len(re.sub(r'[^A-Za-z0-9\u4e00-\u9fff]', '', r['公司名稱']))
        new = clean_name(r['公司名稱'])
        if new != r['公司名稱'] and len(re.sub(r'[^A-Za-z0-9\u4e00-\u9fff]', '', new)) >= 3:
            print(f'  修: [{r["公司名稱"][:50]}] -> [{new[:50]}]')
            r['公司名稱'] = new
            fixed += 1
print(f'清洗粘连名: {fixed} 条')

# 4) 全同数字假号
fake = [(r['公司名稱'], r['電話']) for pool in (main, bak) for r in pool
        if len(set(re.sub(r'\D', '', r['電話'])[-8:])) == 1]
if fake:
    for n, p in fake:
        print(f'  删假号: [{n[:35]}] {p}')
    fs = set(fake)
    main = [r for r in main if (r['公司名稱'], r['電話']) not in fs]
    bak = [r for r in bak if (r['公司名稱'], r['電話']) not in fs]

# 主表补足
need = 10000 - len(main)
if need > 0:
    bs = sorted(bak, key=lambda r: (0 if r['郵箱'].strip() else 1,
                                    0 if r['號碼類型'] == '固话' else 1))
    main += bs[:need]
    bak = bs[need:]
    print(f'主表补足 {need} 条')

# 去重防御
seen_ph, seen_k = set(), set()
fm, fb = [], []
for rows_, tag in ((main, 'm'), (bak, 'b')):
    for r in rows_:
        d8 = re.sub(r'\D', '', r['電話'])[-8:]
        k = nk(r['公司名稱'])
        if d8 in seen_ph or (k and k in seen_k):
            if tag == 'm':
                fb.append(r)
            continue
        seen_ph.add(d8)
        if k:
            seen_k.add(k)
        (fm if tag == 'm' else fb).append(r)

write_out(fm, os.path.join(BASE, 'data', 'hk_contacts_main10000.xlsx'),
          os.path.join(BASE, 'data', 'hk_contacts_main10000.csv'))
write_out(fb, os.path.join(BASE, 'data', 'hk_contacts_backup.xlsx'),
          os.path.join(BASE, 'data', 'hk_contacts_backup.csv'))
print(f'已重写: 主表 {len(fm)} | 备用 {len(fb)}')
