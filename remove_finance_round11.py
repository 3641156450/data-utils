# -*- coding: utf-8 -*-
"""
第11轮清除：金融/资产管理等非实业实体（联网核实依据：SFC 牌照 / 官网业务性质）
  - ARA Asset Management (Prosperity) — SFC 持牌 AMP603，泓富REIT管理人
  - Asp Asset Management (HK) — 资产管理
  - Descartes Global Asset Management — SFC 第9类资产管理（已清盘）
  - Oberweis Asset Management (Asia) — SFC 持牌 APW674，资产管理
  - Firstrade Investments — 美国第一证券，网络券商
  - Preferred Investment Advisors HK — SFC 持牌投资顾问，2907-6889 铁证
  - Value Research Investing Management — 投资管理
  - Chief (HK) Wealth Management — 财富管理
  - Dazzling Sky Assets — 资产管理
  - Nine Peaks Capital Management (Asia) — 资本管理
  - Infinity Capital Corp (Asia) — 投资顾问

保留（查证为实业/非金融）：Sun Xi Ventures(普通商贸)、Financial Times(媒体)、
  International Asset Systems(物流软件)、Capital Fur/Clothing/Metal(实业商号)、
  纯本地 "XX Investment Ltd" 投资控股/贸易商号。

用法:
  python remove_finance_round11.py            # dry-run
  python remove_finance_round11.py --apply     # 备份后删除 + 同步 CSV
"""
import argparse, csv, io, os, re, shutil, sys
import openpyxl
sys.stdout.reconfigure(encoding='utf-8')

XLSX = 'data/hk_contacts.xlsx'
CSV = 'data/hk_contacts.csv'
BAK_X = 'data/hk_contacts.before_round11.xlsx'
BAK_C = 'data/hk_contacts.before_round11.csv'

# (电话纯数字, 公司名关键词) —— 关键词用于二次核对，防误删
TARGETS = [
    ('85221690523', 'ARA Asset Mgt'),
    ('85221690683', 'Asp Asset Mgt'),
    ('85221512171', 'Descartes Global Asset Mgt'),
    ('85222342900', 'Oberweis Asset Mgt'),
    ('85224182280', 'Firstrade Investments'),
    ('85229076889', 'Preferred Investment Adviors'),
    ('85261933383', 'Value Research Investing Management'),
    ('85227446600', 'Chief (Hk) Wealth Managment'),
    ('85228042000', 'Dazzling Sky Assets'),
    ('85228694296', 'Nine Peaks Capital Mgt'),
    ('85225094108', 'Infinity Capital Corp'),
]

def dg(s):
    return re.sub(r'\D', '', str(s or ''))

def load():
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    rows = [list(r[:6]) for r in wb['contacts'].iter_rows(values_only=True)]
    wb.close()
    hdr = rows[0]
    body = [r for r in rows[1:] if any(c is not None and str(c).strip() != '' for c in r)]
    return hdr, body

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    hdr, body = load()
    print(f'当前行数 {len(body)}')

    tel_index = {}
    for i, r in enumerate(body):
        tel_index.setdefault(dg(r[1]), []).append(i)

    remove_idx = set()
    ok = True
    for tel, kw in TARGETS:
        hits = tel_index.get(tel, [])
        if len(hits) != 1:
            print(f'  [ERR] 电话 {tel} 命中 {len(hits)} 行（应为1）: {[body[h][0] for h in hits]}')
            ok = False
            continue
        idx = hits[0]
        name = str(body[idx][0])
        if kw.lower() not in name.lower():
            print(f'  [ERR] 电话 {tel} 对应 "{name}" 不含关键词 "{kw}"')
            ok = False
            continue
        print(f'  [OK] {name} | {body[idx][1]}')
        remove_idx.add(idx)

    if not ok:
        print('\n核对未全部通过，终止（未做任何改动）。')
        sys.exit(1)

    print(f'\n待删除 {len(remove_idx)} 行；删除后 {len(body)-len(remove_idx)} 行')

    if not args.apply:
        print('\n[dry-run] 未写盘。确认无误后加 --apply。')
        return

    shutil.copy2(XLSX, BAK_X)
    shutil.copy2(CSV, BAK_C)
    print(f'已备份 {BAK_X} / {BAK_C}')

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(hdr)
    for i, r in enumerate(body):
        if i not in remove_idx:
            ws.append(['' if c is None else c for c in r])
    tmp_x = XLSX + '.tmp'
    wb.save(tmp_x)
    os.replace(tmp_x, XLSX)

    kept = [r for i, r in enumerate(body) if i not in remove_idx]
    tmp_c = CSV + '.tmp'
    with io.open(tmp_c, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(hdr)
        for r in kept:
            w.writerow(['' if c is None else c for c in r])
    os.replace(tmp_c, CSV)
    print(f'已删除并同步 CSV：{len(kept)} 行')

if __name__ == '__main__':
    main()
