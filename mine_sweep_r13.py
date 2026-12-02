# -*- coding: utf-8 -*-
"""R13: HR 禁项宽词表独立复核(R12 正则的变体盲区)"""
import csv, re, os
from openpyxl import Workbook

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

# 显式删除清单(逐条人工判定过)
DELETE_PATTERNS = [
    # 巨头/政府/法定机构
    r'Hong Kong Jockey Club', r"Officers' Club CSD", r'The Standard Club', r'Emperor Club',
    # 宗教
    r'浸信會', r'教會|教会',
    # 协会组织/公益
    r'Rotary Club', r'Lions Club', r'Fringe Club', r'校友會|校友会', r'Club France',
    r'Ceo Club International', r'Lighthouse Club',
    # 体育/培训(教育禁项)
    r'Sky Muay Thai', r'Pony Club', r'G\.O\.A\.T\. Boxing', r'M15 Roller Skating',
    r'Alpha & Beta Sports', r'Fit Club', r'Golfers', r'Epic Mma', r'九龍板球',
    r"Wan Chai Hornets", r'York Cambridge English', r'Royal Learning', r'Q Kids Club',
    r'Astrology Club', r'Joy Art Club',
    # 车会
    r'Mx5 Club', r'Type R Club', r'Land Rover Club', r'Contax Club', r'Hk Hobie Club', r'Fc Club',
    # 美容/按摩/美甲
    r'Ibeauty Club', r'nail club', r'FOOT JOY CLUB',
    # 金融边缘
    r'Wealthwise Club', r'礦業權交易所',
    # 法律/调解
    r'調解服務', r'Mediation Hunter', r'Joint Mediation Helpline',
    # 停车场(R12漏网)
    r'City Parking',
    # 连锁分店特征
    r'分店\)', r'Place Branch',
]
DEL = re.compile('|'.join(r'(?:%s)' % p for p in DELETE_PATTERNS), re.I)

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

m_keep, b_keep, dropped = [], [], []
for r in main:
    m = DEL.search(r['公司名稱'])
    if m:
        dropped.append(('主', r['公司名稱'][:45], m.group(0)))
    else:
        m_keep.append(r)
for r in bak:
    m = DEL.search(r['公司名稱'])
    if m:
        dropped.append(('备', r['公司名稱'][:45], m.group(0)))
    else:
        b_keep.append(r)

print(f'删除 {len(dropped)} 条:')
for t, nm, w in dropped:
    print(f'  [{t}] {nm} | 命中:{w}')

need = 10000 - len(m_keep)
if need > 0:
    bs = sorted(b_keep, key=lambda r: (0 if r['郵箱'].strip() else 1, 0 if r['號碼類型'] == '固话' else 1))
    m_keep += bs[:need]
    b_keep = bs[need:]
    print(f'从备用补足 {need} 条')
print(f'终态: 主表 {len(m_keep)} | 备用 {len(b_keep)}')

write(m_keep, os.path.join(BASE, 'data', 'hk_contacts_main10000.xlsx'), os.path.join(BASE, 'data', 'hk_contacts_main10000.csv'))
write(b_keep, os.path.join(BASE, 'data', 'hk_contacts_backup.xlsx'), os.path.join(BASE, 'data', 'hk_contacts_backup.csv'))
print('已重写 4 个文件')
