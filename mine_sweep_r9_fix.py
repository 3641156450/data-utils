# -*- coding: utf-8 -*-
"""
mine_sweep_r9_fix.py — 第 9 轮修复
删: 名字含电话的小广告 / 金融衍生品 / 药品 / 美容边缘 / 标题粘连条目 / 解析残渣 / 坏邮箱
修: 清理 ®/【】/隐形字符/垃圾标签粘连(截取粘连前主名)
用法: python mine_sweep_r9_fix.py
"""
import csv
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

DROP = re.compile(
    r'\d{4}\s?\d{4}|TEL[:：]|電話\d|微信|歡迎查詢|歡迎致电|收費平|師傅|師父|'
    r'認股證|牛熊證|Methycobal|BELOTERO|Viartril|Xtreme Lashes|iFinGate|'
    r'^MANUFACTURING\s+LTD$|^INTERNATIONAL\s+LTD$|^COMPANY\s+LIMITED$|'
    r'港珠澳車牌|通渠|開鎖|拖車|回收|維修.*\d{8}', re.I)
# 粘连标题(>=2 个分隔符或含推广词)删除; 单一分隔符的取主名修复
MULTI_SPLIT = re.compile(r'\s*[|｜]\s*.*\s*[|｜]|www\.|\bSEO\b|\bWeb Design\b|furniture & home|Online|網購平台|專門店|品牌]')
CLEAN_CHARS = re.compile(r'®|【([^】]*)】|\u200b|\u200c|\u200d|\ufeff|\u00ad|Member Name:.*$')
SPLIT_NAME = re.compile(r'\s*[|｜]\s*')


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


def process(r):
    """返回 (action, reason): drop / fix / keep"""
    name = r['公司名稱']
    mail = r['郵箱'].strip().lower()
    if DROP.search(name):
        return 'drop', f'真雷 {DROP.search(name).group(0)[:12]}'
    if mail.endswith('milonic.com') or mail.endswith('.top'):
        return 'drop', f'坏邮箱 {mail}'
    if MULTI_SPLIT.search(name):
        return 'drop', f'标题粘连[{name[:30]}]'
    if SPLIT_NAME.search(name):
        main_name = SPLIT_NAME.split(name)[0].strip()
        if len(re.sub(r'[^A-Za-z0-9\u4e00-\u9fff]', '', main_name)) >= 3:
            return 'fix', main_name
        return 'drop', f'粘连无法修复[{name[:30]}]'
    new_name = CLEAN_CHARS.sub(lambda m: m.group(1) if m.group(1) else '', name).strip()
    if new_name != name and len(re.sub(r'[^A-Za-z0-9\u4e00-\u9fff]', '', new_name)) >= 3:
        return 'fix', new_name
    if new_name != name:
        return 'drop', f'清理后过短[{name[:30]}]'
    return 'keep', ''


main = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_main10000.csv'), encoding='utf-8-sig')))
bak = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_backup.csv'), encoding='utf-8-sig')))

drops, fixes = [], []
for label, pool in (('主表', main), ('备用', bak)):
    for r in pool:
        act, val = process(r)
        if act == 'drop':
            drops.append((label, r, val))
        elif act == 'fix':
            fixes.append((label, r, val))
print(f'删除 {len(drops)} 条 / 修复 {len(fixes)} 条')
for label, r, v in drops[:50]:
    print(f'  [删 {label}] {v} | {r["電話"]}')
if len(drops) > 50:
    print(f'  ...另 {len(drops) - 50} 条')
for label, r, v in fixes[:30]:
    print(f'  [修 {label}] [{r["公司名稱"][:40]}] -> [{v[:40]}]')

ids = set((r['公司名稱'], r['電話']) for _, r, _ in drops)
main = [r for r in main if (r['公司名稱'], r['電話']) not in ids]
bak = [r for r in bak if (r['公司名稱'], r['電話']) not in ids]
fixed_names = {}
for label, r, v in fixes:
    key = (r['公司名稱'], r['電話'])
    pool = main if label == '主表' else bak
    for rr in pool:
        if (rr['公司名稱'], rr['電話']) == key:
            rr['公司名稱'] = v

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
