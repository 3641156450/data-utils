# -*- coding: utf-8 -*-
"""
mine_sweep_r8.py — 第 8 轮微扫: 脏公司名残渣(活体回访暴露)
极短名/纯数字名/连接词残渣名(Co., Ltd. / 89268 / 323 类解析垃圾)从双表剔除, 主表补足。
用法: python mine_sweep_r8.py
"""
import csv
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

JUNK_START = re.compile(
    r'^(Co|Ltd|Limited|Inc|Company|Comp|Holdings?|Intl|Int|and|the|of|for|hk|hongkong|'
    r'company|group|enterpris|industrial|manufactur|trading|international|'
    r'電話|傳真|tel|fax|email|地址|contact)\b[.,]?\s*(Ltd|Limited|Company|Co)?[.,]*$', re.I)


def dirty(name):
    n = name.strip()
    if not n:
        return '空名'
    # 公司名就是电话号码(解析残渣)
    if re.fullmatch(r'[(\+]?\s*852[\s)\-]*[\d\s\-()]+', n):
        return f'电话号码式名[{n}]'
    letters = re.sub(r'[^A-Za-z0-9\u4e00-\u9fff]', '', n)
    # 纯数字名(89268/323)
    if re.fullmatch(r'[0-9]+', letters):
        return f'纯数字名[{n}]'
    # 无名号残渣: COMPANY LIMITED / INTERNATIONAL LTD / Co., Ltd.
    if JUNK_START.match(n):
        return f'残渣名[{n}]'
    return None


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

m = [(r, dirty(r['公司名稱'])) for r in main]
m = [(r, w) for r, w in m if w]
b = [(r, dirty(r['公司名稱'])) for r in bak]
b = [(r, w) for r, w in b if w]
print(f'脏名命中: 主表 {len(m)} | 备用 {len(b)}')
for r, w in m + b:
    print(f'  - {w} | {r["電話"]} | {r["來源鏈接"][:60]}')

if m or b:
    ids = set((r['公司名稱'], r['電話']) for r, _ in m + b)
    main = [r for r in main if (r['公司名稱'], r['電話']) not in ids]
    bak = [r for r in bak if (r['公司名稱'], r['電話']) not in ids]
    need = 10000 - len(main)
    if need > 0:
        bs = sorted(bak, key=lambda r: (0 if r['郵箱'].strip() else 1,
                                        0 if r['號碼類型'] == '固话' else 1))
        main += bs[:need]
        bak = bs[need:]
        print(f'主表补足 {need} 条')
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
