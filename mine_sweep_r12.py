# -*- coding: utf-8 -*-
"""R12: HR 新增禁项(協會来源+行业/停车场/连锁店) + 法律盲区补扫 + 补足主表"""
import csv, re, os
from openpyxl import Workbook

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

# 1) 协会来源(數據源非 hotfrog)整体禁
# 2) 公司名协会组织词(中文+英文 association; Alliance 为商号误报保留)
ASSOC_NAME = re.compile(
    r'協會|协会|商會|商会|學會|学会|同學會|同学会|同業會|工會|工会|聯會|联会|總會|总会|'
    r'公會|公会|會館|会馆|車會|车会|八和會館|\bassociation\b|\bunion\b|\bfederation\b', re.I)
# 3) 停车场
PARK = re.compile(r'停車場|停车场|\bcar\s*park\b|\bcarpark\b|Wilson Parking|泊車|泊车', re.I)
# 4) 连锁: 真连锁品牌+中文字面; Supply Chain/Chain 商号保留
CHAIN = re.compile(
    r'連鎖|连锁|吉野家|7-?Eleven|麥當勞|麦当劳|星巴克|Starbucks|肯德基|大家樂|大快活|'
    r'美心(?:快餐|西餅| MX)?|Circle ?K|OK便利店|便利店|譚仔|海皇粥店|優品360|Japan Home|'
    r'日本城|Living Plaza|惠康|Wellcome|ParknShop|屈臣氏|Watsons|萬寧|Mannings|莎莎|SaSa|'
    r'卓悅|City Chain|McDonald|\bKFC\b', re.I)
# 5) 律所/法律
LAW = re.compile(
    r'\blaw\s*(?:firm|office|offices|co|company)\b|law offices|律師|律师|律師事務|律师事务所|'
    r'solicitors?\b|barristers?\b|\bOrrick\b|China E-law|Law\.asia|China Law Magazine|'
    r'Construction Law|Out-law|Law In The Middle East|Korner Law|Redneck Law|Devils Advocate|'
    r'Michael Andrew Law|Emily Pui-yu Law', re.I)
# 6) 体育会(Hkfc Rugby 等)
SPORT = re.compile(r'Hkfc Rugby|\bRugby\b|\bFootball Club\b', re.I)


def is_delete(r):
    name = r['公司名稱']
    if 'hotfrog' not in r['數據源'].lower():
        return '协会来源'
    if ASSOC_NAME.search(name):
        return f'协会组织[{ASSOC_NAME.search(name).group(0)}]'
    if PARK.search(name):
        return f'停车场[{PARK.search(name).group(0)}]'
    if CHAIN.search(name):
        return f'连锁[{CHAIN.search(name).group(0)}]'
    if LAW.search(name):
        return f'法律[{LAW.search(name).group(0)}]'
    if SPORT.search(name):
        return '体育会'
    return None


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

m_keep, b_keep, reasons = [], [], {}
for r in main:
    why = is_delete(r)
    if why:
        reasons.setdefault(why, []).append(r)
    else:
        m_keep.append(r)
for r in bak:
    if not is_delete(r):
        b_keep.append(r)

print(f'主表剔除 {len(main)-len(m_keep)} 条, 分类:')
for k, v in sorted(reasons.items()):
    print(f'  {k}: {len(v)}')
print(f'备用剔除 {len(bak)-len(b_keep)} 条')

# 补足主表(备用全 hotfrog, 均过同规则)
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
