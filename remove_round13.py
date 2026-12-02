# -*- coding: utf-8 -*-
"""
第13轮综合清除（用户点名四类）：
  A. 8字头转接号/可疑号（81条）—— 香港81/82为个人转接号，83/85/86/88为空壳贸易商号
  B. 非实业公司（旅游/餐饮/零售/纯管理咨询）—— HR要求"最好都是实业"
  C. 漏网上市/跨国/央企（第12轮联网核实）
  D. （邮箱无法补采——yelo数据源硬限制，不删数据，另在报告说明）

用法:
  python remove_round13.py            # dry-run
  python remove_round13.py --apply     # 备份后删除 + 同步CSV
用电话(纯数字)唯一定位，避免弯引号/空格导致匹配失败。
"""
import argparse, csv, io, os, re, shutil, sys
import openpyxl
sys.stdout.reconfigure(encoding='utf-8')

XLSX = 'data/hk_contacts.xlsx'
CSV = 'data/hk_contacts.csv'
BAK_X = 'data/hk_contacts.before_round13.xlsx'
BAK_C = 'data/hk_contacts.before_round13.csv'

# C. 漏网上市/跨国/央企（联网核实，电话与官网/港交所吻合）
BIGCO = [
    ('85225069336', 'Analog Devices'),            # ADI 官方PDF东南亚总部 2506 9336
    ('85231186800', 'China Resources Cement Holdings'),  # 华润水泥 1313.HK
    ('85225871096', 'China Resources Cement Co'), # 华润水泥关联
    ('85228283664', 'China Resources Logistics'), # 华润物流
    ('85224972735', 'China Resources Petrochems'),# 华润化工
    ('85228543977', 'China Resources Trdg'),      # 华润贸易
    ('85228243811', 'China Resources Petroleum'), # 华润石油
    ('85228028318', 'Angang Group'),              # 鞍钢集团在港子公司，官网en.ansteel.cn
    ('85228666398', 'Castrol (China)'),           # 嘉实多 BP集团
    ('85229676552', 'Metrohm China'),             # 瑞士万通跨国仪器
]

# B. 非实业公司（旅游/餐饮/零售/纯管理咨询，逐条人工判断；工程/建筑顾问保留）
NONIND = [
    ('85227356023', 'Chu Kong Tourism'),          # 旅游
    ('85229403361', 'Federal Catering'),          # 餐饮
    ('85221373811', 'Baby Kingdom'),              # 母婴零售
    ('85222527773', 'Happy Cow'),                 # 餐饮
    ('85297384398', 'Hong Kong Street Eats'),     # 餐饮
    ('85228277787', 'Anne Florist'),              # 花店零售
    ('85226450208', 'Florist Creation'),          # 花店零售
    ('85231651603', 'A Pub (Hk)'),                # 酒吧
    ('85234234613', 'Primex Coffee'),             # 咖啡零售
    ('85225251010', 'MASSAGE VENUS'),             # 按摩服务
    ('85227303008', 'Hong Cheung Travel'),        # 旅行社
    ('85223118831', 'Potential Travel Serv'),     # 旅行社
    ('85225424428', 'China Westrn Tour'),         # 旅行社
    ('85227708322', 'Kong Kow Hire Car & Travel'),# 旅游包车
    # 纯管理咨询（不含工程/建筑/技术属性）
    ('85225212988', 'Cherry Mt Consulting'),
    ('85223318128', 'Best Consultant Holding'),
    ('85229722888', 'S T I Consultants'),
    ('85225289378', 'Tehermographic Consultants'),
    ('85231707697', 'Asia Group Consultants'),
    ('85225375622', 'Charpac Consultants'),
    ('85225722293', 'Bsa Consultants'),
    ('85229920003', 'Bicad Consultancy'),
    ('85221486186', 'Citiway Consultants'),
    ('85228068772', 'Come Consultant'),
    ('85223593116', 'Consultant Associates'),
    ('85223631893', 'Excel Group Consultants'),
    ('85224124769', 'Faith Mark Consultants'),
    ('85225666890', 'Jcl Consultants'),
    ('85226708199', 'Landco Consultants'),
    ('85225081813', 'Pkl Consultants'),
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
    errors = []

    # A. 8字头号码：直接按号段规则命中（不依赖关键词）
    a_cnt = 0
    for i, r in enumerate(body):
        tel = dg(r[1])
        if tel.startswith('852'):
            tel = tel[3:]
        if tel.startswith('8'):
            remove_idx.add(i)
            a_cnt += 1
    print(f'\n[A] 8字头号码 {a_cnt} 条')

    # B + C：电话唯一定位 + 公司名关键词二次核对
    for label, targets in [('B 非实业', NONIND), ('C 大企业', BIGCO)]:
        ok = 0
        print(f'\n[{label}]')
        for tel, kw in targets:
            hits = tel_index.get(tel, [])
            if len(hits) != 1:
                errors.append(f'{label} 电话{tel}命中{len(hits)}行: {[body[h][0] for h in hits]}')
                continue
            idx = hits[0]
            name = str(body[idx][0])
            if kw.lower() not in name.lower():
                errors.append(f'{label} 电话{tel}对应"{name}"不含"{kw}"')
                continue
            print(f'  [OK] {name} | {body[idx][1]}')
            remove_idx.add(idx)
            ok += 1
        print(f'  小计 {ok}/{len(targets)}')

    if errors:
        print('\n[ERR] 以下核对失败（未写盘）:')
        for e in errors:
            print('  ', e)
        sys.exit(1)

    print(f'\n总计待删除 {len(remove_idx)} 行；删除后 {len(body)-len(remove_idx)} 行')

    if not args.apply:
        print('\n[dry-run] 未写盘。确认后加 --apply。')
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
