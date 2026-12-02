# -*- coding: utf-8 -*-
"""R11: dataxxxx — emailxx/phonexxxxx/xsourcexxxxx/xxxx/xxxxx/xxxx"""
import csv, re, os, sys
from collections import Counter, defaultdict
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']

MAIL_RE = re.compile(r'^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$')
PHONE_RE = re.compile(r'^\+852 [23569]\d{3} \d{4}$')

#
KNOWN_DOMAINS = {
    'www.siteA.rg', 'siteA.rg',
    'www.hkwatch.org', 'www.hketa.rg', 'www.pwsdal.com', 'www.hkkp.org',
    'www.hkmma.org.example', 'www.jewelryshows.org', 'www.hkdea.com', 'jja.com.rg',
    'www.hksfc-tsf.com', 'www.hkoptical.org.example', 'www.hkgbca.com', 'hkfootwear.org',
    'fiata.org', 'www.hkiaia.org', 'exhibitions.org.example', 'regionmarble.org',
    'hk3dpa.org', 'www.hkgsgu.org', 'www.hkcbmia.com.rg', 'www.acra.org.example',
    'esca.rg', 'mail.hkff.org', 'hkpswta.com', 'www.hkama.org.example',
    'www.hkelectro-plating.com', 'www.hkfc.org.example', 'hkmdc.org.example', 'www.tmhk.net',
}


def load(p):
    return list(csv.DictReader(open(p, encoding='utf-8-sig')))


def audit(rows, label):
    issues = defaultdict(list)
    for i, r in enumerate(rows):
        name = r['companyxx']
        mail = r['email'].strip()
        phone = r['phone'].strip()
        link = r['xsourcexx'].strip()
        cat = r['xx'].strip()
#
        if mail and not MAIL_RE.match(mail):
            issues['A-emailxx'].append((i, mail, name))
        if mail and ('..' in mail or mail.startswith('.') or mail.endswith('.')):
            issues['A2-emailxx'].append((i, mail, name))
#
        if not PHONE_RE.match(phone):
            issues['B-phonexx'].append((i, phone, name))
        else:
            d = re.sub(r'\D', '', phone)[-8:]
            expect = 'xx' if d[0] in '23' else ('xx' if d[0] in '569' else '?')
            if expect != '?' and r['numberxx'] != expect:
                issues['B2-xxxx'].append((i, phone + '/' + r['numberxx'] + '/' + expect, name))
#
        for col in HEAD:
            v = r[col]
            if v != v.strip() or '  ' in v or '\u3000' in v or '\t' in v or '\n' in v or '\r' in v:
                issues['C-xxxx'].append((i, f'{col}=[{v[:40]}]', name[:30]))
                break
#
        if link:
            try:
                netloc = urlparse(link).netloc.lower()
            except Exception:
                netloc = '?'
            if netloc not in KNOWN_DOMAINS and 'siteA' not in netloc:
                issues['D-xxxxsourcexx'].append((i, netloc, name[:30]))
        elif r['datasource'].strip().lower().find('siteA') >= 0:
            pass  # siteA xxxxxx; xxxxassociationxxxx
#
        if not cat:
            issues['E-xxx'].append((i, '', name[:30]))
    return issues


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else 'rg_contacts_main10000.csv'
    rows = load(os.path.join(BASE, 'data', which))
    issues = audit(rows, which)
    total = 0
    for k in sorted(issues):
        v = issues[k]
        total += len(v)
        print(f'== {k}: {len(v)}')
        for i, detail, name in v[:15]:
            print(f'   [{i}] {detail} | {name}')
    print(f'-- {which}: x {len(rows)} x, xx {total} x')
#
    nc = Counter(re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', r['companyxx'].lower()) for r in rows)
    multi = sum(1 for v in nc.values() if v > 1)
    print(f'-- xxxxx(xx/xxxx, xxx): {multi} x')


if __name__ == '__main__':
    main()
