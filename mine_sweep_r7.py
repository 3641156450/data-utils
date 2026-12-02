# -*- coding: utf-8 -*-
"""
mine_sweep_r7.py — 第 7 轮排雷(全新角度)
A. 简体字行业词全量 + 英文医疗/宗教/法律边缘词(therapy/counsel/seminary/parish/mosque/領事館...)扫双表
B. 活体回访: 随机抽主表 HotFrog 条目真实抓取来源页, 验证 HTTP 200 + 电话出现在页面
   (协会源页面为静态名单页, 单独抽样)
用法: python mine_sweep_r7.py [--sample N] [--no-live]
"""
import csv
import os
import random
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

# ---- A. 第 7 轮词典: 简体全量 + 上轮漏掉的英文边缘词 ----
R7_SIMP = re.compile(
    # 简体医疗
    r'医院|诊所|医疗|医药|制药|药品|牙医|牙科|中医|西医|儿科|妇产|骨科|皮肤科|眼科|'
    r'脊椎|康复|养老|敬老|疗养|体检|化验|诊断|义肢|助听|假牙|兽医院|宠物医|'
    # 简体法律
    r'律师|法律|公证处|'
    # 简体教育
    r'学校|教育|培训|大学|学院|幼儿园|书院|补习|'
    # 简体宗教
    r'教会|寺庙|教堂|清真寺|'
    # 简体金融
    r'银行|保险|证券|金融|财务|信贷|放债|贷款|按揭|外汇|兑换|找换|典当|'
    # 简体秘书
    r'秘书|公司注册|商业登记|'
    # 简体政府/协会
    r'政府|民政|政务|协会|商会|工会|联合会|总会|基金会', re.I)
R7_EN = re.compile(
    r'\btherap(y|ist)\b|osteopath|psychotherap|psycholog|counsell?ing|counsel(?:l?or)\b|'
    r'seminar(y|ies)\b|theologic|diocesan|parish\b|mosque|gurdwara|\bshrine\b|'
    r'領事館|领事馆|總領事|总领事|使館|使馆|'
    r'\bsurgery\b(?!.*engineer)|surgeon|'
    r'\bmidwife|veterinar|vet clinic|'
    r'\bspa\b(?!ce)|massage\b|美容院(?!.*用品)', re.I)
R7_KEEP = re.compile(
    r'工程|五金|機|机械|貿易|贸易|製造|制造|實業|实业|建材|模具|傢俬|家俬|'
    r'Thermometer|Thermal|Thermostat|Spa\s*(?:Sauna|Steam|Pool|Cover|Filtration)|'
    r'Counseling.*制造| bathroom|Bathroom|Kitchens?|Furniture|Hardware|Packaging|'
    r'Semiconductor|半導體|半导体|Parish.*steel|Surgery.*Lab|'
    r'化妆品|化妝品|美容用品|美容产品|美容產品|美妆', re.I)


def static_sweep(rows, label):
    mines = []
    for r in rows:
        name = r['公司名稱']
        if R7_KEEP.search(name):
            continue
        hit = R7_SIMP.search(name)
        if hit:
            mines.append((r, f'简体 {hit.group(0)}'))
            continue
        hit = R7_EN.search(name)
        if hit:
            mines.append((r, f'英文/边缘 {hit.group(0)}'))
    print(f'[{label}] R7 静态命中: {len(mines)}')
    for r, w in mines:
        print(f'  - {w} | {r["公司名稱"][:45]} | {r["電話"]}')
    return mines


# ---- B. 活体回访 ----
def live_check(main, sample_n):
    from curl_cffi import requests as creq
    hotfrog_rows = [r for r in main if 'hotfrog' in (r['數據源'] or '').lower()]
    assoc_rows = [r for r in main if 'hotfrog' not in (r['數據源'] or '').lower()]
    random.seed(20261120)
    picks = random.sample(hotfrog_rows, min(sample_n, len(hotfrog_rows)))
    picks += random.sample(assoc_rows, min(max(5, sample_n // 5), len(assoc_rows)))
    print(f'\n[live] 抽样回访 {len(picks)} 条 (HotFrog {min(sample_n,len(hotfrog_rows))} + 协会 {len(picks)-min(sample_n,len(hotfrog_rows))})')
    ok = fail_net = fail_phone = 0
    fails = []
    for r in picks:
        url = r['來源鏈接']
        d8 = re.sub(r'\D', '', r['電話'])
        if d8.startswith('852'):
            d8 = d8[3:]
        tel_variants = [d8, f'{d8[:4]} {d8[4:]}', f'+852 {d8[:4]} {d8[4:]}',
                        f'(852) {d8[:4]} {d8[4:]}', f'852{d8}']
        try:
            resp = creq.get(url, impersonate='chrome', timeout=25)
            if resp.status_code != 200:
                fail_net += 1
                fails.append((r, f'HTTP {resp.status_code}'))
                continue
            html = resp.text
            found = any(v in html for v in tel_variants)
            if found:
                ok += 1
            else:
                fail_phone += 1
                fails.append((r, '电话未出现在页面'))
        except Exception as e:
            fail_net += 1
            fails.append((r, f'网络异常 {type(e).__name__}'))
    print(f'[live] 结果: 电话验证通过 {ok} | 页面异常 {fail_net} | 电话不匹配 {fail_phone}')
    for r, why in fails:
        print(f'  - {why} | {r["公司名稱"][:35]} | {r["電話"]} | {r["來源鏈接"][:60]}')
    return ok, fail_net, fail_phone, fails


def main():
    no_live = '--no-live' in sys.argv
    sample_n = 40
    if '--sample' in sys.argv:
        sample_n = int(sys.argv[sys.argv.index('--sample') + 1])

    main = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_main10000.csv'), encoding='utf-8-sig')))
    bak = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_backup.csv'), encoding='utf-8-sig')))

    m1 = static_sweep(main, '主表')
    m2 = static_sweep(bak, '备用表')

    live_res = None
    if not no_live:
        live_res = live_check(main, sample_n)

    # 修复: 静态真雷从双表剔除并补足
    if m1 or m2:
        mine_ids = set()
        for r, _ in m1 + m2:
            mine_ids.add((r['公司名稱'], r['電話']))
        main = [r for r in main if (r['公司名稱'], r['電話']) not in mine_ids]
        bak = [r for r in bak if (r['公司名稱'], r['電話']) not in mine_ids]
        need = 10000 - len(main)
        if need > 0:
            bak_sorted = sorted(bak, key=lambda r: (0 if r['郵箱'].strip() else 1,
                                                    0 if r['號碼類型'] == '固话' else 1))
            main += bak_sorted[:need]
            bak = bak_sorted[need:]
            print(f'\n[fix] 主表补足 {need} 条')

        def nk(s):
            return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())
        seen_ph, seen_nk = set(), set()
        fm, fb = [], []
        for r in main:
            d8 = re.sub(r'\D', '', r['電話'])[-8:]
            k = nk(r['公司名稱'])
            if d8 in seen_ph or (k and k in seen_nk):
                fb.append(r); continue
            seen_ph.add(d8); seen_nk.add(k) if k else None
            fm.append(r)
        for r in bak:
            d8 = re.sub(r'\D', '', r['電話'])[-8:]
            k = nk(r['公司名稱'])
            if d8 in seen_ph or (k and k in seen_nk):
                continue
            seen_ph.add(d8); seen_nk.add(k) if k else None
            fb.append(r)
        from openpyxl import Workbook
        for rows_, xp, cp in ((fm, 'hk_contacts_main10000.xlsx', 'hk_contacts_main10000.csv'),
                              (fb, 'hk_contacts_backup.xlsx', 'hk_contacts_backup.csv')):
            with open(os.path.join(BASE, 'data', cp), 'w', encoding='utf-8-sig', newline='') as f:
                w = csv.DictWriter(f, fieldnames=HEAD)
                w.writeheader()
                for r in rows_:
                    w.writerow({k: r[k] for k in HEAD})
            wb = Workbook(); ws = wb.active; ws.title = 'contacts'; ws.append(HEAD)
            for r in rows_:
                ws.append([r[k] for k in HEAD])
            wb.save(os.path.join(BASE, 'data', xp))
        print(f'[fix] 已重写: 主表 {len(fm)} | 备用 {len(fb)}')


if __name__ == '__main__':
    main()
