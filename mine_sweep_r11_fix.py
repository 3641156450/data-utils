# -*- coding: utf-8 -*-
"""R11 fix: 脏名删除/修复 + 邮箱语法修复 + 补足主表"""
import csv, re, os
from openpyxl import Workbook

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']
MAIL_RE = re.compile(r'^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$')

DELETE_KEYS = {
    ('Dr. Titania Tong', '+852 2810 1801'),      # 牙医诊所 URL=dental-care 医疗雷
    ('sallyyau123', '+852 2789 0358'),           # 用户名式脏名
    ('Vicupid Nail KWUN TONG 觀塘美甲', None),    # 美甲=美容
    ('jeunesse shops', None),                     # Jeunesse 保健品直销
}
# 导航/字母表粘连脏名前缀
DIRTY_PREFIX = re.compile(r'^(新聞中心|K L M N O P Q|供應商 塑膠電鍍)')
REPAIR = {'K L M N O P Q R S T U V W X Y Z Apex Design & Engineering Co Ltd': 'Apex Design & Engineering Co Ltd'}


def nk(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())


def fix_mail(m):
    m = m.strip()
    if not m:
        return ''
    if ';' in m:
        m = m.split(';')[0].strip()
    if MAIL_RE.match(m):
        return m
    # 可安全截断的尾巴粘连: xxx@hotmail.com-<hash>
    mm = re.match(r'^([A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,})[-._]', m)
    if mm and MAIL_RE.match(mm.group(1)):
        return mm.group(1)
    return ''  # 截断/乱码邮箱清空


def is_delete(r):
    n = r['公司名稱'].strip()
    for name, phone in DELETE_KEYS:
        if n == name and (phone is None or r['電話'] == phone):
            return True
    if DIRTY_PREFIX.match(n) and nk(n) not in {nk(v) for v in REPAIR.values()}:
        return True
    return False


def process(rows):
    keep, dropped, repaired = [], 0, 0
    for r in rows:
        n = r['公司名稱'].strip()
        if n in REPAIR:
            r['公司名稱'] = REPAIR[n]
            repaired += 1
        new_mail = fix_mail(r['郵箱'])
        if new_mail != r['郵箱'].strip():
            r['郵箱'] = new_mail
            repaired += 1
        if is_delete(r):
            dropped += 1
        else:
            keep.append(r)
    return keep, dropped, repaired


def write(rows, xp, cp):
    with open(cp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=HEAD)
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in HEAD})
    wb = Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(HEAD)
    for r in rows:
        ws.append([r[k] for k in HEAD])
    wb.save(xp)


main = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_main10000.csv'), encoding='utf-8-sig')))
bak = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_backup.csv'), encoding='utf-8-sig')))

main, d1, r1 = process(main)
bak, d2, r2 = process(bak)
print(f'主表: 删 {d1}, 修 {r1} | 备用: 删 {d2}, 修 {r2}')

# 补足主表
need = 10000 - len(main)
if need > 0:
    bs = sorted(bak, key=lambda r: (0 if r['郵箱'].strip() else 1, 0 if r['號碼類型'] == '固话' else 1))
    main += bs[:need]
    bak = bs[need:]
print(f'补足 {max(need, 0)} → 主表 {len(main)} | 备用 {len(bak)}')

# 去重防御(电话)
seen = set()
m2 = []
for r in main:
    k = re.sub(r'\D', '', r['電話'])[-8:]
    if k in seen:
        continue
    seen.add(k)
    m2.append(r)
print(f'主表电话去重防御: {len(main)} → {len(m2)}')
main = m2

write(main, os.path.join(BASE, 'data', 'hk_contacts_main10000.xlsx'), os.path.join(BASE, 'data', 'hk_contacts_main10000.csv'))
write(bak, os.path.join(BASE, 'data', 'hk_contacts_backup.xlsx'), os.path.join(BASE, 'data', 'hk_contacts_backup.csv'))
print('已重写 4 个文件')

# R11B 追加(固化): 补习平台
TUTOR = re.compile(r'^Tutor(?:Match|360|reng|Way)', re.I)
