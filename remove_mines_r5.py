# -*- coding: utf-8 -*-
"""
remove_mines_r5.py — 第 5 轮排雷修复
把 mine_sweep_final.py 查出的真雷从 主表+备用表 全池剔除,
主表从备用表按原排序策略(带邮箱优先、固话优先)补足 10,000 条, 重写 4 个文件。
误报白名单: 書局(书店零售) / court(屋苑名) / 金業(金银首饰业总会会员=珠宝实业)
用法: python remove_mines_r5.py
"""
import csv
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
D = lambda n: os.path.join(BASE, 'data', n)
MAIN_CSV, MAIN_XLSX = D('hk_contacts_main10000.csv'), D('hk_contacts_main10000.xlsx')
BAK_CSV, BAK_XLSX = D('hk_contacts_backup.csv'), D('hk_contacts_backup.xlsx')
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

# ---- 第 5 轮真雷规则(人工逐条判定后固化) ----
R5_MED = re.compile(
    r'眼科|視光師|视光師|眼科視光|驗光|验光|視力|视力|驗眼|验眼|脊醫|脊医|脊骨|物理治療|物理治疗|physiotherap|chiropract|'
    r'orthopa|植髮|植发|皮膚及激光|皮膚激光|皮膚科|皮膚護理|皮肤科|醫學|医学|醫學美容|医学美容|'
    r'醫療美容|optometrist|dermat|牙齒|牙齿|牙科|兒科|儿科|婦產|妇产|骨科|針灸|针灸|推拿|'
    r'助聽|助听|醫生|医生|醫師|医师|診所|诊所|護理服務|护理服务|護聯|悉護|護老|护老|安老|復康|复康|康復|康复|'
    r'氣功|气功|藥劑|药剂|醫美|医美', re.I)
R5_MED_KEEP = re.compile(r'視光學|视光学|石材護理|石材护理|地氈|地毯|皮革護理|傢俬|家具|汽車護理|車身護理|皮具護理|光學有限公司|光学有限公司', re.I)
R5_FIN = re.compile(
    r'找換|找换|匯款|汇款|兌換|兑换|貨幣|货币|money.?exchange|forex|外匯|外汇|'
    r'按揭|mortgage|貸款|贷款|lending|放債|放债|私人貸|私人贷', re.I)
R5_REL = re.compile(r'基督|福音|教會|教会|宣道|彌撒|弥撒|清真|佛堂|廟|庙|播道|聖公會|圣公会|天主教', re.I)
R5_GOV = re.compile(r'議員|议员|辦事處(?!.*有限公司)|办事处(?!.*有限公司)|政府部門|政府部门', re.I)
R5_GIANT = re.compile(r'^CMA\s|Underwriters Laboratories|Bureau Veritas|SGS Hong Kong|Intertek|TÜV|TUV\b|DNV\b|UL Solutions', re.I)
R5_EDU_MAIL = re.compile(r'@([A-Za-z0-9.\-]*\.)?edu(\.hk)?$', re.I)


def is_mine(r):
    name = r['公司名稱']
    if R5_MED_KEEP.search(name):
        return None
    if R5_MED.search(name):
        return f'医疗 {R5_MED.search(name).group(0)}'
    if R5_FIN.search(name):
        return f'金融 {R5_FIN.search(name).group(0)}'
    if R5_REL.search(name):
        return f'宗教 {R5_REL.search(name).group(0)}'
    if R5_GOV.search(name) and '有限公司' not in name:
        return f'政府/政治 {R5_GOV.search(name).group(0)}'
    if R5_GIANT.search(name):
        return f'跨国巨头/检定 {name[:20]}'
    if R5_EDU_MAIL.search(r['郵箱']):
        return f'教育域名邮箱 {r["郵箱"]}'
    return None


def write_out(rows_, xlsx_path, csv_path):
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as f:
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
    wb.save(xlsx_path)


main = list(csv.DictReader(open(MAIN_CSV, encoding='utf-8-sig')))
bak = list(csv.DictReader(open(BAK_CSV, encoding='utf-8-sig')))
print(f'主表 {len(main)} | 备用 {len(bak)}')

main_keep, main_drop = [], []
for r in main:
    reason = is_mine(r)
    if reason:
        main_drop.append((r, reason))
    else:
        main_keep.append(r)
bak_keep, bak_drop = [], []
for r in bak:
    reason = is_mine(r)
    if reason:
        bak_drop.append((r, reason))
    else:
        bak_keep.append(r)

print(f'主表剔除 {len(main_drop)} 条:')
for r, why in main_drop:
    print(f'  - {why} | {r["公司名稱"][:40]} | {r["電話"]}')
print(f'备用表剔除 {len(bak_drop)} 条:')
for r, why in bak_drop[:30]:
    print(f'  - {why} | {r["公司名稱"][:40]} | {r["電話"]}')
if len(bak_drop) > 30:
    print(f'  ...(另 {len(bak_drop)-30} 条)')

# 补足: 备用表剩余按(带邮箱优先, 固话优先, 原序)排序, 取差额
need = 10000 - len(main_keep)
bak_sorted = sorted(bak_keep,
                    key=lambda r: (0 if r['郵箱'].strip() else 1,
                                   0 if r['號碼類型'] == '固话' else 1))
promoted = bak_sorted[:need]
new_backup = bak_sorted[need:]
new_main = main_keep + promoted
print(f'主表 {len(main_keep)} + 补 {len(promoted)} = {len(new_main)} | 新备用 {len(new_backup)}')

# 防御: 主表内电话/公司名不得重复(备用补进来可能撞主表已有)
def nk(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())

seen_ph, seen_nk = set(), set()
final_main, final_bak = [], []
for r in new_main:
    d8 = re.sub(r'\D', '', r['電話'])[-8:]
    k = nk(r['公司名稱'])
    if d8 in seen_ph or (k and k in seen_nk):
        final_bak.append(r)
        continue
    seen_ph.add(d8)
    if k:
        seen_nk.add(k)
    final_main.append(r)
for r in new_backup:
    d8 = re.sub(r'\D', '', r['電話'])[-8:]
    k = nk(r['公司名稱'])
    if d8 in seen_ph or (k and k in seen_nk):
        continue
    seen_ph.add(d8)
    if k:
        seen_nk.add(k)
    final_bak.append(r)
print(f'去重后: 主表 {len(final_main)} | 备用 {len(final_bak)}')

# 若去重后主表不足 1 万, 从备用继续补
if len(final_main) < 10000 and final_bak:
    extra = final_bak[:10000 - len(final_main)]
    final_main += extra
    final_bak = final_bak[len(extra):]
    print(f'二次补足: 主表 {len(final_main)} | 备用 {len(final_bak)}')

write_out(final_main, MAIN_XLSX, MAIN_CSV)
write_out(final_bak, BAK_XLSX, BAK_CSV)
print('已重写 4 个文件')
