# -*- coding: utf-8 -*-
"""
remove_mines_r6.py — 第 6 轮排雷修复(备用表专项 + 全池规则加固)
remove_mines_r5.py 规则缺口补全:
  - pawn 典当(金融)  - nursing 护理/护老  - acupuncture 针灸  - 皮膚療法/治療/體檢
  - DNA/Bio-rad/Core Lab 检测巨头    - 政府法定机构(墳場委員會/補償管理局/藝術發展局/鄉事委員會/敬師運動/發展局)
  - 企業註冊/註冊服務(秘书类)        - 佛學(宗教)        - Englishtown(在线教育)
  - 占位邮箱(email.com / domain.com / yourname@)
对 主表+备用表 全池应用, 主表若被剔则从备用补足。
用法: python remove_mines_r6.py
"""
import csv
import re

BASE = __file__.rsplit('\\', 1)[0] if '\\' in __file__ else '.'
import os
BASE = os.path.dirname(os.path.abspath(__file__))
D = lambda n: os.path.join(BASE, 'data', n)
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

R6 = re.compile(
    r'\bpawn|典當|典当|nursing|護老|护老|安老|療養|疗养|'
    r'acupuncture|針灸|针灸|皮膚.*?(療法|治療)|皮肤.*?(疗法|治疗)|濕疹|湿疹|體檢|体检|'
    r'\bDNA\b|Bio-?rad|Core Lab|Englishtown|'
    r'墳場|坟场|鄉事委員會|乡事委员会|補償管理局|补偿管理局|藝術發展局|艺术发展局|'
    r'敬師|敬师|發展局|发展局|佛學|佛学|'
    r'企業註冊|企业注册|註冊服務|注册服务', re.I)
PLACEHOLDER_MAIL = re.compile(r'@(email\.com|domain\.com)$', re.I)


def is_mine(r):
    name = r['公司名稱']
    # 检测实验室白名单: 材料检测/设计实验室非医疗
    if re.search(r'Metals Testing|FT Laboratories|Kam.s Laboratories|專業化驗|专业化验|'
                 r'Sdtl Biofactor|Design Laboratory|Emission Laboratory', name, re.I):
        return None
    if R6.search(name):
        return f'R6 {R6.search(name).group(0)}'
    if PLACEHOLDER_MAIL.search(r['郵箱']):
        return f'占位邮箱 {r["郵箱"]}'
    return None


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


main = list(csv.DictReader(open(D('hk_contacts_main10000.csv'), encoding='utf-8-sig')))
bak = list(csv.DictReader(open(D('hk_contacts_backup.csv'), encoding='utf-8-sig')))

main_drop = [(r, is_mine(r)) for r in main]
main_mines = [(r, w) for r, w in main_drop if w]
bak_mines = [(r, is_mine(r)) for r in bak]
bak_mines = [(r, w) for r, w in bak_mines if w]

print(f'主表 R6 雷数: {len(main_mines)}')
for r, w in main_mines:
    print(f'  - {w} | {r["公司名稱"][:40]} | {r["電話"]}')
print(f'备用表 R6 雷数: {len(bak_mines)}')
for r, w in bak_mines:
    print(f'  - {w} | {r["公司名稱"][:40]} | {r["電話"]}')

main = [r for r in main if not is_mine(r)]
bak = [r for r in bak if not is_mine(r)]

# 主表补足
need = 10000 - len(main)
if need > 0:
    bak_sorted = sorted(bak, key=lambda r: (0 if r['郵箱'].strip() else 1,
                                            0 if r['號碼類型'] == '固话' else 1))
    main += bak_sorted[:need]
    bak = bak_sorted[need:]
    print(f'主表补足 {need} 条')

# 去重防御
def nk(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())

seen_ph, seen_nk = set(), set()
final_main = []
for r in main:
    d8 = re.sub(r'\D', '', r['電話'])[-8:]
    k = nk(r['公司名稱'])
    if d8 in seen_ph or (k and k in seen_nk):
        bak.append(r)
        continue
    seen_ph.add(d8)
    if k:
        seen_nk.add(k)
    final_main.append(r)
final_bak = []
for r in bak:
    d8 = re.sub(r'\D', '', r['電話'])[-8:]
    k = nk(r['公司名稱'])
    if d8 in seen_ph or (k and k in seen_nk):
        continue
    seen_ph.add(d8)
    if k:
        seen_nk.add(k)
    final_bak.append(r)

print(f'最终: 主表 {len(final_main)} | 备用 {len(final_bak)}')
write_out(final_main, D('hk_contacts_main10000.xlsx'), D('hk_contacts_main10000.csv'))
write_out(final_bak, D('hk_contacts_backup.xlsx'), D('hk_contacts_backup.csv'))
print('已重写 4 个文件')
