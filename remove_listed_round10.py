# -*- coding: utf-8 -*-
"""
第10轮清除：上一轮遗漏的港股上市 / 跨国集团 / 持牌金融机构。
联网核实依据（股票代码或官网电话吻合）：
  华晨中国 1114.HK、震雄集团 0057.HK、胜狮货柜 0716.HK、深圳国际 0152.HK、
  中国煤层气 8270.HK、中油港燃 8132.HK、伟易达 0303.HK、中国奥园 3883.HK、
  环球印馆 8448.HK、L&A International 8195.HK、Zibao Metals(LSE:ZBO)、
  载通国际/九巴 0062 系、大有融资(原 Menlo Capital, SFC 持牌)、
  Noritz 能率(东证 5943.T)在港控股实体。

用法：
  python remove_listed_round10.py            # dry-run，只核对不写
  python remove_listed_round10.py --apply     # 备份后实际删除 + 同步 CSV
用电话(纯数字)唯一定位，避免弯引号/空格导致精确匹配失败。
"""
import argparse, csv, io, os, re, shutil, sys
import openpyxl
sys.stdout.reconfigure(encoding='utf-8')

XLSX = 'data/hk_contacts.xlsx'
CSV = 'data/hk_contacts.csv'
BAK_X = 'data/hk_contacts.before_round10c.xlsx'
BAK_C = 'data/hk_contacts.before_round10c.csv'

# 补删：跨国集团 / 持牌金融（官网/立法会文件电话吻合）
TARGETS = [
    ('85227755300', 'Akzo Nobel'),              # 阿克苏诺贝尔，官网 2775 5300 吻合
    ('85236558228', 'AEGON DIRECT MARKETING'),  # 荷兰国际保险集团，金融
    ('85223763000', 'Maxim Integrated Prods'),  # 美信半导体，美国跨国集团
]

def dg(s):
    return re.sub(r'\D', '', str(s or ''))

def load():
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    rows = [list(r[:6]) for r in wb['contacts'].iter_rows(values_only=True)]
    wb.close()  # 释放文件句柄，否则后续 os.replace 会因自占用失败
    hdr = rows[0]
    body = [r for r in rows[1:] if any(c is not None and str(c).strip() != '' for c in r)]
    return hdr, body

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    hdr, body = load()
    print(f'当前行数 {len(body)}')

    # dry-run 核对：每个电话必须唯一命中，且公司名关键词匹配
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

    # 备份
    shutil.copy2(XLSX, BAK_X)
    shutil.copy2(CSV, BAK_C)
    print(f'已备份 {BAK_X} / {BAK_C}')

    # 写 xlsx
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

    # 同步 csv（UTF-8 BOM）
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
