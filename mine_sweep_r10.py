# -*- coding: utf-8 -*-
"""
mine_sweep_r10.py — 第 10 轮: 壳公司特征 + 假号 + 异常名 + 大样本活体回访
A. 同邮箱挂 >=3 家不同公司(秘书/代理壳公司特征, HR 禁秘书行业)
B. 同一来源链接挂 >=2 家不同公司(解析错乱特征)
C. 假号检测: 全重复数字/顺序数字/全 0 段/含 0000/1234
D. 超长公司名(>80 有效字符)与空格异常
E. 活体回访: 主表 30 + 备用 30 (清关会话, 验证电话在页面)
用法: python mine_sweep_r10.py [--no-live]
"""
import csv
import os
import random
import re
import sys
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']


def nk(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())


def fake_phone(d8):
    if len(set(d8)) == 1:
        return '全同数字'
    if d8 in ('12345678', '87654321', '00000000', '99999999', '88888888'):
        return '测试号'
    if '0000' in d8:
        return '含0000'
    if '1234' in d8 or '4321' in d8:
        return '顺序数字'
    inc = all(int(d8[i + 1]) - int(d8[i]) == 1 for i in range(7))
    dec = all(int(d8[i + 1]) - int(d8[i]) == -1 for i in range(7))
    if inc or dec:
        return '顺序数字'
    return None


def main():
    no_live = '--no-live' in sys.argv
    main_rows = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_main10000.csv'), encoding='utf-8-sig')))
    bak_rows = list(csv.DictReader(open(os.path.join(BASE, 'data', 'hk_contacts_backup.csv'), encoding='utf-8-sig')))

    # ---- A. 同邮箱挂多家公司 ----
    mail_map = defaultdict(set)
    for label, rows in (('主', main_rows), ('备', bak_rows)):
        for r in rows:
            mail = r['郵箱'].strip().lower()
            if mail and '@' in mail:
                dom = mail.split('@', 1)[1]
                if not any(dom.endswith(f) for f in ('gmail.com', 'yahoo.com', 'yahoo.com.hk', 'hotmail.com', 'outlook.com', 'hotmail.com.hk', 'netvigator.com', 'hongkong.com')):
                    mail_map[mail].add((label, r['公司名稱']))
    multi_mail = {m: v for m, v in mail_map.items() if len(v) >= 3}
    print(f'== A. 同邮箱挂>=3家公司: {len(multi_mail)} 个邮箱 ==')
    for m, v in sorted(multi_mail.items(), key=lambda x: -len(x[1]))[:25]:
        print(f'  {m} -> {len(v)} 家: {[n[:18] for _, n in list(v)[:5]]}')

    # ---- B. 同链接挂多家公司 ----
    link_map = defaultdict(set)
    for label, rows in (('主', main_rows), ('备', bak_rows)):
        for r in rows:
            link_map[r['來源鏈接']].add((label, r['公司名稱']))
    multi_link = {l: v for l, v in link_map.items() if len(v) >= 2}
    print(f'\n== B. 同链接挂>=2家公司: {len(multi_link)} 个链接 ==')
    for l, v in list(multi_link.items())[:20]:
        print(f'  {l[:70]} -> {[n[:20] for _, n in list(v)[:4]]}')

    # ---- C. 假号 ----
    hits_c = []
    for label, rows in (('主', main_rows), ('备', bak_rows)):
        for r in rows:
            d8 = re.sub(r'\D', '', r['電話'])[-8:]
            w = fake_phone(d8)
            if w:
                hits_c.append((label, r, w))
    print(f'\n== C. 假号: {len(hits_c)} ==')
    for label, r, w in hits_c[:20]:
        print(f'  [{label}] {w} | {r["公司名稱"][:35]} | {r["電話"]}')

    # ---- D. 超长名 ----
    hits_d = []
    for label, rows in (('主', main_rows), ('备', bak_rows)):
        for r in rows:
            letters = len(re.sub(r'[^A-Za-z0-9\u4e00-\u9fff]', '', r['公司名稱']))
            if letters > 60:
                hits_d.append((label, r, letters))
    print(f'\n== D. 超长名(>60有效字符): {len(hits_d)} ==')
    for label, r, n in hits_d[:15]:
        print(f'  [{label}] {n}字 | [{r["公司名稱"][:70]}] | {r["電話"]}')

    # ---- E. 活体回访 ----
    if not no_live:
        import warnings
        warnings.filterwarnings('ignore')
        import urllib3
        urllib3.disable_warnings()
        from curl_cffi import requests as creq
        sys.path.insert(0, BASE)
        import importlib
        import harvest_hotfrog as hf
        importlib.reload(hf)
        random.seed(20261122)
        hf_picks = random.sample([r for r in main_rows if 'hotfrog' in (r['數據源'] or '').lower()], 30)
        hf_picks += random.sample([r for r in bak_rows if 'hotfrog' in (r['數據源'] or '').lower()], 30)
        assoc_picks = random.sample([r for r in main_rows if 'hotfrog' not in (r['數據源'] or '').lower()], 8)
        print(f'\n== E. 活体回访 {len(hf_picks) + len(assoc_picks)} 条 ==')
        sess = creq.Session(impersonate='chrome')
        ok = dead = mismatch = 0
        for r in hf_picks + assoc_picks:
            d8 = re.sub(r'\D', '', r['電話'])
            if d8.startswith('852'):
                d8 = d8[3:]
            variants = [d8, f'{d8[:4]} {d8[4:]}', f'+852 {d8[:4]} {d8[4:]}']
            try:
                html = hf.fetch(r['來源鏈接'], sess)
                if html is None:
                    dead += 1
                    print(f'  [失败] {r["公司名稱"][:30]} | {r["電話"]} | {r["來源鏈接"][:55]}')
                elif any(v in html for v in variants):
                    ok += 1
                else:
                    mismatch += 1
                    print(f'  [电话不匹配] {r["公司名稱"][:30]} | {r["電話"]} | {r["來源鏈接"][:55]}')
            except Exception as e:
                dead += 1
                print(f'  [异常] {type(e).__name__} | {r["公司名稱"][:30]} | {r["來源鏈接"][:55]}')
        print(f'  结果: 电话匹配 {ok} | 抓取失败 {dead} | 电话不匹配 {mismatch}')


if __name__ == '__main__':
    main()
