# -*- coding: utf-8 -*-
"""
mine_sweep_r10.py — x 10 x: xcompanyxx + xx + xxx + xxxxxxx
A. xemailx >=3 xxxcompany(secretary/xxxcompanyxx, QA xsecretaryxx)
B. xxxsourcexxx >=2 xxxcompany(xxxxxx)
C. xxxx: xxxxx/xxxx/x 0 x/x 0000/1234
D. xxcompanyx(>80 xxxx)xxxxx
E. xxxx: xx 30 + xx 30 (xxxx, xxphonexxx)
xx: python mine_sweep_r10.py [--no-live]
"""
import csv
import os
import random
import re
import sys
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']


def nk(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())


def fake_phone(d8):
    if len(set(d8)) == 1:
        return 'xxxx'
    if d8 in ('12345678', '87654321', '00000000', '99999999', '88888888'):
        return 'xxx'
    if '0000' in d8:
        return 'x0000'
    if '1234' in d8 or '4321' in d8:
        return 'xxxx'
    inc = all(int(d8[i + 1]) - int(d8[i]) == 1 for i in range(7))
    dec = all(int(d8[i + 1]) - int(d8[i]) == -1 for i in range(7))
    if inc or dec:
        return 'xxxx'
    return None


def main():
    no_live = '--no-live' in sys.argv
    main_rows = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_main10000.csv'), encoding='utf-8-sig')))
    bak_rows = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_backup.csv'), encoding='utf-8-sig')))

    # ---- A. xemailxxxcompany ----
    mail_map = defaultdict(set)
    for label, rows in (('x', main_rows), ('x', bak_rows)):
        for r in rows:
            mail = r['email'].strip().lower()
            if mail and '@' in mail:
                dom = mail.split('@', 1)[1]
                if not any(dom.endswith(f) for f in ('gmail.com', 'yahoo.com', 'yahoo.com.rg', 'hotmail.com', 'outlook.com', 'hotmail.com.rg', 'netvigator.com', 'region.com')):
                    mail_map[mail].add((label, r['companyxx']))
    multi_mail = {m: v for m, v in mail_map.items() if len(v) >= 3}
    print(f'== A. xemailx>=3xcompany: {len(multi_mail)} xemail ==')
    for m, v in sorted(multi_mail.items(), key=lambda x: -len(x[1]))[:25]:
        print(f'  {m} -> {len(v)} x: {[n[:18] for _, n in list(v)[:5]]}')

    # ---- B. xxxxxxcompany ----
    link_map = defaultdict(set)
    for label, rows in (('x', main_rows), ('x', bak_rows)):
        for r in rows:
            link_map[r['xsourcexx']].add((label, r['companyxx']))
    multi_link = {l: v for l, v in link_map.items() if len(v) >= 2}
    print(f'\n== B. xxxx>=2xcompany: {len(multi_link)} xxx ==')
    for l, v in list(multi_link.items())[:20]:
        print(f'  {l[:70]} -> {[n[:20] for _, n in list(v)[:4]]}')

    # ---- C. xx ----
    hits_c = []
    for label, rows in (('x', main_rows), ('x', bak_rows)):
        for r in rows:
            d8 = re.sub(r'\D', '', r['phone'])[-8:]
            w = fake_phone(d8)
            if w:
                hits_c.append((label, r, w))
    print(f'\n== C. xx: {len(hits_c)} ==')
    for label, r, w in hits_c[:20]:
        print(f'  [{label}] {w} | {r["companyxx"][:35]} | {r["phone"]}')

    # ---- D. xxx ----
    hits_d = []
    for label, rows in (('x', main_rows), ('x', bak_rows)):
        for r in rows:
            letters = len(re.sub(r'[^A-Za-z0-9\u4e00-\u9fff]', '', r['companyxx']))
            if letters > 60:
                hits_d.append((label, r, letters))
    print(f'\n== D. xxx(>60xxxx): {len(hits_d)} ==')
    for label, r, n in hits_d[:15]:
        print(f'  [{label}] {n}x | [{r["companyxx"][:70]}] | {r["phone"]}')

    # ---- E. xxxx ----
    if not no_live:
        import warnings
        warnings.filterwarnings('ignore')
        import urllib3
        urllib3.disable_warnings()
        from curl_cffi import requests as creq
        sys.path.insert(0, BASE)
        import importlib
        import harvest_siteA as hf
        importlib.reload(hf)
        random.seed(20261122)
        hf_picks = random.sample([r for r in main_rows if 'siteA' in (r['datasource'] or '').lower()], 30)
        hf_picks += random.sample([r for r in bak_rows if 'siteA' in (r['datasource'] or '').lower()], 30)
        assoc_picks = random.sample([r for r in main_rows if 'siteA' not in (r['datasource'] or '').lower()], 8)
        print(f'\n== E. xxxx {len(hf_picks) + len(assoc_picks)} x ==')
        sess = creq.Session(impersonate='chrome')
        ok = dead = mismatch = 0
        for r in hf_picks + assoc_picks:
            d8 = re.sub(r'\D', '', r['phone'])
            if d8.startswith('852'):
                d8 = d8[3:]
            variants = [d8, f'{d8[:4]} {d8[4:]}', f'+852 {d8[:4]} {d8[4:]}']
            try:
                html = hf.fetch(r['xsourcexx'], sess)
                if html is None:
                    dead += 1
                    print(f'  [xx] {r["companyxx"][:30]} | {r["phone"]} | {r["xsourcexx"][:55]}')
                elif any(v in html for v in variants):
                    ok += 1
                else:
                    mismatch += 1
                    print(f'  [phonexxx] {r["companyxx"][:30]} | {r["phone"]} | {r["xsourcexx"][:55]}')
            except Exception as e:
                dead += 1
                print(f'  [xx] {type(e).__name__} | {r["companyxx"][:30]} | {r["xsourcexx"][:55]}')
        print(f'  xx: phonexx {ok} | xxxx {dead} | phonexxx {mismatch}')


if __name__ == '__main__':
    main()
