# -*- coding: utf-8 -*-
"""
mine_sweep_r9.py — x 9 x: dataxxxx(xxx)
A. xxxx/xxxxxx(xxx | · 【】xxxx/xxxx/xxxx)
B. xxxxphonexxcompanyx(xxxxxx)
C. associationsourcexx: xxxxx / PDF xxxx / datasourcexxxxxx
D. emailxxxx(TLD xxx + JSx/CDN xx)
E. xxxxxx(R5 xxxxxx 0)
xx: python mine_sweep_r9.py
"""
import csv
import os
import re
import sys
from collections import Counter
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

INVISIBLE = re.compile(r'[\u200b\u200c\u200d\ufeff\u00ad]')
JUNK_CHARS = re.compile(r'[|｜·•◆★☆→←▪▫◾◽©®™‼【】〖〗]')
JUNK_START = re.compile(r'^[【\[「『(（]?[xxxxxx]', re.I)
PHONE_IN_NAME = re.compile(r'\d{4}\s*\d{4}|\+852')
BAD_TLD = re.compile(r'\.(xyz|top|click|link|loan|work|country|gq|cf|tk|ml|ga)$', re.I)
JS_DOMAIN = re.compile(r'milonic|gstatic|jquery|bootstrapcdn|cloudflare|w3schools|fontawesome|gravatar|wp\.com|disqus', re.I)


def nk(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s.lower())


def main():
    main_rows = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_main10000.csv'), encoding='utf-8-sig')))
    bak_rows = list(csv.DictReader(open(os.path.join(BASE, 'data', 'rg_contacts_backup.csv'), encoding='utf-8-sig')))

    # ---- A. xxxx/xxxx ----
    hits_a = []
    for label, rows in (('xx', main_rows), ('xx', bak_rows)):
        for r in rows:
            name = r['companyxx']
            w = None
            if INVISIBLE.search(name):
                w = 'xxxx'
            elif JUNK_CHARS.search(name):
                w = f'xxxx[{JUNK_CHARS.search(name).group(0)}]'
            elif JUNK_START.search(name):
                w = 'xxxxxx'
            elif name != name.strip():
                w = 'xxxx'
            elif PHONE_IN_NAME.search(name):
                w = 'xxxphone'
            if w:
                hits_a.append((label, r, w))
    print(f'== A. xxxx/xxxx: {len(hits_a)} ==')
    for label, r, w in hits_a[:60]:
        print(f'  [{label}] {w} | [{r["companyxx"][:55]}] | {r["phone"]}')
    if len(hits_a) > 60:
        print(f'  ...x {len(hits_a) - 60} x')

    # ---- B. xxxxxx ----
    ph_map = {}
    hits_b = []
    for r in main_rows:
        d8 = re.sub(r'\D', '', r['phone'])[-8:]
        ph_map.setdefault(d8, []).append(r)
    for r in bak_rows:
        d8 = re.sub(r'\D', '', r['phone'])[-8:]
        if d8 in ph_map:
            m0 = ph_map[d8][0]
            if nk(m0['companyxx']) != nk(r['companyxx']):
                hits_b.append((m0, r))
    print(f'\n== B. xxxxxx: {len(hits_b)} ==')
    for m0, b0 in hits_b[:40]:
        print(f'  x[{m0["companyxx"][:35]}] vs x[{b0["companyxx"][:35]}] | {m0["phone"]}')

    # ---- C. associationsourcexx ----
    assoc = [r for r in main_rows if 'siteA' not in (r['datasource'] or '').lower()]
    print(f'\n== C. associationsource {len(assoc)} x ==')
    src_cnt = Counter(r['datasource'] for r in assoc)
    for k, v in src_cnt.most_common():
        print(f'  {k}: {v}')
    pdf_links = [r for r in assoc if r['xsourcexx'].lower().endswith('.pdf')]
    print(f'  PDF xx: {len(pdf_links)} x')
    for r in pdf_links[:10]:
        print(f'    - {r["datasource"]} | [{r["companyxx"][:40]}] | {r["xsourcexx"][:70]}')
#
    junk_assoc = [r for r in assoc if JUNK_START.search(r['companyxx']) or JUNK_CHARS.search(r['companyxx'])]
    print(f'  associationsourcexxx: {len(junk_assoc)}')
    for r in junk_assoc[:10]:
        print(f'    - [{r["companyxx"][:45]}] | {r["phone"]}')

    # ---- D. emailxxxx ----
    hits_d = []
    for label, rows in (('xx', main_rows), ('xx', bak_rows)):
        for r in rows:
            mail = r['email'].strip()
            if not mail or '@' not in mail:
                continue
            dom = mail.split('@', 1)[1].lower()
            if BAD_TLD.search(dom):
                hits_d.append((label, r, f'xxTLD {dom}'))
            elif JS_DOMAIN.search(dom):
                hits_d.append((label, r, f'JSxxx {dom}'))
    print(f'\n== D. emailxxxx: {len(hits_d)} ==')
    for label, r, w in hits_d[:30]:
        print(f'  [{label}] {w} | {r["companyxx"][:35]} | {r["email"]}')

    # ---- E. xxxxxx ----
    CAT_BAN = re.compile(
        r'med|medical|x|med|x|xx|xx|xx|xx|xx|xx|xx|x|law|legal|law\b|'
        r'education|school|training|training|college|school|education|academy|tutor|'
        r'religion|church|church|church|temple|xx|xx|'
        r'finance|bank|bank|insurance|insurance|securities|securities|investment|investment|xaffairs|xx|credit|credit|'
        r'financ|bank|insurance|securit|loan|mortgage|secretary|secretary|secretarial|'
        r'government|government|gov\b', re.I)
    hits_e = [r for r in main_rows if CAT_BAN.search(r['xx'])]
    print(f'\n== E. xxxxxxxx: {len(hits_e)} ==')

    print('\n[R9 xxx] xxxxxx: A=%d B=%d C_residue=%d D=%d E=%d' % (
        len(hits_a), len(hits_b), len(junk_assoc), len(hits_d), len(hits_e)))


if __name__ == '__main__':
    main()
