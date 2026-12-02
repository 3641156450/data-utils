# -*- coding: utf-8 -*-
"""
mine_sweep_r19.py — 备用池全量复筛(ban_rules 最终合并版首扫) + 校验器误收修复后清理

背景:
  ban_rules 由 12 个历史排雷脚本 AST 合并而来, 但存在三类合并缺陷(本次全部修复):
    A. 校验器误收: r11 的 MAIL_RE/PHONE_RE 是「不匹配才报问题」的语法校验正则,
       语义与禁雷相反, 收进来等于「邮箱格式合法=雷」→ VALIDITY_SKIP 排除
    B. 字段越界: PHONE_IN_NAME/NAME_WIDE/ASSOC_NAME/CHAIN/R7B/R7_EN/R5_MED/JS_DOMAIN
       源脚本只查公司名(或链接), 合并版扫了全部字段 → FIELD_SCOPE 恢复
       (香港商家邮箱带自家电话数字 wpk25171920@gmail.com 是好邮箱, 不是雷)
    C. 人工豁免丢失: GOV_WIDE 的 court(屋苑名)/ofca(URL base64 子串) → RULE_HIT_EXCLUDE
  另修复: 类别字段 CAT_BAN 提到 KEEP 之前(与 R18 URL 分类同理),
  揪出 OSM 源 shop=optician→类别「医疗」被名字保护词(眼鏡)短路的漏网。

处置(2026-11-20 复筛 21,986 条):
  - 删 28 条: 会计秘书 6(slug accounting) / forex 金融 4 / 医疗 4 / spa-centre 1 /
    垃圾字符(®™·•) 6 / 金鋪 / 訂房處(處\b) / Laboratory 系列 4 / OSM 误标医疗 1 /
    HKUSU(港大学生会, 协会+教育双禁区, 人工判雷)
  - 保留 2 条(R5_MED 字段越界误伤): Glowbiotics HK / Derm-Mart
  - 主表只报告不动(已交付禁动)

用法:
  python mine_sweep_r19.py --dry-run   # 只报告
  python mine_sweep_r19.py             # 实删备用池 csv+xlsx(原子替换)
"""
import csv
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
BACKUP_CSV = os.path.join(DATA, 'hk_contacts_backup.csv')
MAIN_CSV = os.path.join(DATA, 'hk_contacts_main10000.csv')
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

sys.path.insert(0, BASE)
import ban_rules  # noqa: E402

# 人工判雷(规则没罩住但明确踩 HR 禁区的)
MANUAL_MINES = {
    'HKUSU': '協會+教育双禁区(港大学生会)',
}


def key_of(row):
    return (row['公司名稱'], row['電話'], row['來源鏈接'])


def sweep(path, delete):
    n_total = n_del = 0
    rows, dels = [], []
    with open(path, encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == HEAD, f'表头不一致: {reader.fieldnames}'
        for r in reader:
            n_total += 1
            m = ban_rules.is_mine(r['公司名稱'], r['郵箱'], r['來源鏈接'], r['類別'])
            manual = MANUAL_MINES.get(r['公司名稱'])
            if m or manual:
                why = f'{m[0]}|{m[1]}' if m else f'人工|{manual}'
                dels.append((r['公司名稱'][:40], r['電話'], r['類別'], why))
                if delete:
                    continue
            rows.append(r)
    if delete and len(rows) < n_total:
        tmp = path + '.tmp'
        with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=HEAD)
            w.writeheader()
            for r in rows:
                w.writerow({k: r[k] for k in HEAD})
        os.replace(tmp, path)
        from openpyxl import load_workbook, Workbook
        xlsx = path.replace('.csv', '.xlsx')
        wb = Workbook()
        ws = wb.active
        ws.title = 'contacts'
        ws.append(HEAD)
        for r in rows:
            ws.append([r[k] for k in HEAD])
        wb.save(xlsx + '.tmp')
        os.replace(xlsx + '.tmp', xlsx)
    return n_total, n_del if not delete else n_total - len(rows), dels


def main():
    delete = '--dry-run' not in sys.argv
    print(f'=== R19 备用池全量复筛({"实删" if delete else "dry-run"}) ===')
    n, d, dels = sweep(BACKUP_CSV, delete)
    print(f'备用池: {n} 条, 命中 {d} 条')
    for name, phone, cat, why in dels:
        print(f'  删: {name} | {phone} | {cat} | {why}')
    nm, dm, delsm = sweep(MAIN_CSV, False)   # 主表只报告不动
    print(f'主表(只报告不动): {nm} 条, 命中 {dm} 条')
    for name, phone, cat, why in delsm:
        print(f'  [记录在案] {name} | {phone} | {cat} | {why}')
    if delete:
        print(f'完成: 备用池 {n} -> {n - d}')


if __name__ == '__main__':
    main()
