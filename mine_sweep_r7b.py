# -*- coding: utf-8 -*-
"""
mine_sweep_r7b.py — 第 7 轮补丁: 活体回访暴露的词表漏网
新增: 保险/巨头(lululemon/Metlife/保险词)、名录类(目錄/directory)、宗教媒体(broadcast/廣播)、
体育培训(golf/tennis/swimming/sports club)、营地教育(camp)、
并复用 harvest_hotfrog 的清关会话做正规活体回访(验证链接存活+电话匹配)。
用法: python mine_sweep_r7b.py [--sample N] [--no-live]
"""
import csv
import os
import random
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

R7B = re.compile(
    # 保险/金融巨头(上轮活体抓到 Metlife; GIANT 词表缺口)
    r'lululemon|metlife|aflac|allianz|generali|tokio marine|fubon|transamerica|'
    r'zurich(?!.*工程)|aviva|sun life|宏利|安盛|友邦|保誠|保诚|'
    # 名录/黄页类(會計師樓目錄被抓)
    r'目錄$|目录$|\bdirectory\b|名錄$|名录$|指南$'
    # 宗教媒体(远东广播)
    r'broadca|廣播|广播|'
    # 体育培训(HR 教育禁项)
    r'\bgolf\b|\btennis\b|swimming\b|swim school|體育會|体育会|球會|球会|'
    r'足球|籃球|篮球|羽毛球|游泳(?!用品)|'
    # 营地教育
    r'\bcamp\b(?!ing|site|us)', re.I)
R7B_KEEP = re.compile(
    r'工程|五金|模具|貿易|贸易|製造|制造|實業|实业|建材|'
    r'Golf.*(?:Equipment|Club Manufacturer|Goods|Bags?)|球拍|球桿|球杆|'
    r' swimming pool|泳池|Swimming Pool|Pool Equipment|'
    r'Camp(?:ing|us)|露營|露营|帳篷|帐篷|'
    r'廣告|广告|Broadcasting Equipment|廣播設備|广播设备|'
    r'Thermometer|指南針|指南针|'
    # 第7b轮人工判定误报(零售/钟表/旅行社不属禁项)
    r'Zurich\s*(?:Watch)|Watch\s*Co|旅行社|Table Tennis (?:Shop|World)|'
    r'羽毛球專門店|羽毛球专门店|球衣專門店|球衣专门店', re.I)


def nk(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())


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


def is_mine(r):
    name = r['公司名稱']
    if R7B_KEEP.search(name):
        return None
    hit = R7B.search(name)
    return hit.group(0) if hit else None


def live_check(main, sample_n):
    """带清关会话的活体回访: 构造 curl_cffi 会话 + fetch(u, sess) 自动解 ALTCHA"""
    sys.path.insert(0, BASE)
    import importlib
    from curl_cffi import requests as creq
    import harvest_hotfrog as hf
    importlib.reload(hf)
    import warnings
    warnings.filterwarnings('ignore')
    import urllib3
    urllib3.disable_warnings()

    hotfrog_rows = [r for r in main if 'hotfrog' in (r['數據源'] or '').lower()]
    assoc_rows = [r for r in main if 'hotfrog' not in (r['數據源'] or '').lower()]
    random.seed(20261121)
    picks = random.sample(hotfrog_rows, min(sample_n, len(hotfrog_rows)))
    picks += random.sample(assoc_rows, min(max(5, sample_n // 5), len(assoc_rows)))
    print(f'\n[live-2] 清关会话回访 {len(picks)} 条')
    sess = creq.Session(impersonate='chrome')
    ok = dead = mismatch = 0
    fails = []
    for r in picks:
        url = r['來源鏈接']
        d8 = re.sub(r'\D', '', r['電話'])
        if d8.startswith('852'):
            d8 = d8[3:]
        variants = [d8, f'{d8[:4]} {d8[4:]}', f'+852 {d8[:4]} {d8[4:]}']
        try:
            html = hf.fetch(url, sess)
            if html is None:
                dead += 1
                fails.append((r, '页面抓取失败/404'))
                continue
            if any(v in html for v in variants):
                ok += 1
            else:
                mismatch += 1
                fails.append((r, '电话未在页面'))
        except Exception as e:
            dead += 1
            fails.append((r, f'{type(e).__name__}: {str(e)[:60]}'))
    print(f'[live-2] 结果: 电话匹配 {ok} | 抓取失败 {dead} | 电话不匹配 {mismatch}')
    for r, why in fails:
        print(f'  - {why} | {r["公司名稱"][:35]} | {r["電話"]} | {r["來源鏈接"][:60]}')
    return ok, dead, mismatch


def main():
    no_live = '--no-live' in sys.argv
    sample_n = 40
    if '--sample' in sys.argv:
        sample_n = int(sys.argv[sys.argv.index('--sample') + 1])

    main = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_main10000.csv'), encoding='utf-8-sig')))
    bak = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_backup.csv'), encoding='utf-8-sig')))

    m1 = [(r, is_mine(r)) for r in main]
    m1 = [(r, w) for r, w in m1 if w]
    m2 = [(r, is_mine(r)) for r in bak]
    m2 = [(r, w) for r, w in m2 if w]
    print(f'R7B 静态命中: 主表 {len(m1)} | 备用表 {len(m2)}')
    for r, w in m1 + m2:
        print(f'  - {w} | {r["公司名稱"][:45]} | {r["電話"]}')

    if m1 or m2:
        ids = set((r['公司名稱'], r['電話']) for r, _ in m1 + m2)
        main = [r for r in main if (r['公司名稱'], r['電話']) not in ids]
        bak = [r for r in bak if (r['公司名稱'], r['電話']) not in ids]
        need = 10000 - len(main)
        if need > 0:
            bs = sorted(bak, key=lambda r: (0 if r['郵箱'].strip() else 1,
                                            0 if r['號碼類型'] == '固话' else 1))
            main += bs[:need]
            bak = bs[need:]
            print(f'[fix] 主表补足 {need} 条')
        # 去重防御
        seen_ph, seen_k = set(), set()
        fm, fb = [], []
        for rows_, tag in ((main, 'm'), (bak, 'b')):
            for r in rows_:
                d8 = re.sub(r'\D', '', r['電話'])[-8:]
                k = nk(r['公司名稱'])
                if d8 in seen_ph or (k and k in seen_k):
                    if tag == 'm':
                        fb.append(r)
                    continue
                seen_ph.add(d8)
                if k:
                    seen_k.add(k)
                (fm if tag == 'm' else fb).append(r)
        write_out(fm, os.path.join(BASE, 'data', 'hk_contacts_main10000.xlsx'),
                  os.path.join(BASE, 'data', 'hk_contacts_main10000.csv'))
        write_out(fb, os.path.join(BASE, 'data', 'hk_contacts_backup.xlsx'),
                  os.path.join(BASE, 'data', 'hk_contacts_backup.csv'))
        print(f'[fix] 已重写: 主表 {len(fm)} | 备用 {len(fb)}')
        main = fm

    if not no_live:
        live_check(main, sample_n)


if __name__ == '__main__':
    main()
