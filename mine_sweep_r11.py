# -*- coding: utf-8 -*-
"""R11: 数据卫生终审 — 邮箱语法/电话类型一致性/来源域名封闭集/空白字符/类别完整性/同名分行"""
import csv, re, os, sys
from collections import Counter, defaultdict
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']

MAIL_RE = re.compile(r'^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$')
PHONE_RE = re.compile(r'^\+852 [23569]\d{3} \d{4}$')

# 已知合法来源域名封闭集合(HotFrog + 采集时白名单协会官方站)
KNOWN_DOMAINS = {
    'www.hotfrog.hk', 'hotfrog.hk',
    'www.hkwatch.org', 'www.hketa.hk', 'www.pwsdal.com', 'www.hkkp.org',
    'www.hkmma.org.hk', 'www.jewelryshows.org', 'www.hkdea.com', 'jja.com.hk',
    'www.hksfc-tsf.com', 'www.hkoptical.org.hk', 'www.hkgbca.com', 'hkfootwear.org',
    'fiata.org', 'www.hkiaia.org', 'exhibitions.org.hk', 'hongkongmarble.org',
    'hk3dpa.org', 'www.hkgsgu.org', 'www.hkcbmia.com.hk', 'www.acra.org.hk',
    'esca.hk', 'mail.hkff.org', 'hkpswta.com', 'www.hkama.org.hk',
    'www.hkelectro-plating.com', 'www.hkfc.org.hk', 'hkmdc.org.hk', 'www.tmhk.net',
}


def load(p):
    return list(csv.DictReader(open(p, encoding='utf-8-sig')))


def audit(rows, label):
    issues = defaultdict(list)
    for i, r in enumerate(rows):
        name = r['公司名稱']
        mail = r['郵箱'].strip()
        phone = r['電話'].strip()
        link = r['來源鏈接'].strip()
        cat = r['類別'].strip()
        # A. 邮箱语法
        if mail and not MAIL_RE.match(mail):
            issues['A-邮箱语法'].append((i, mail, name))
        if mail and ('..' in mail or mail.startswith('.') or mail.endswith('.')):
            issues['A2-邮箱怪点'].append((i, mail, name))
        # B. 电话格式 + 类型一致性
        if not PHONE_RE.match(phone):
            issues['B-电话格式'].append((i, phone, name))
        else:
            d = re.sub(r'\D', '', phone)[-8:]
            expect = '固话' if d[0] in '23' else ('手机' if d[0] in '569' else '?')
            if expect != '?' and r['號碼類型'] != expect:
                issues['B2-类型不符'].append((i, phone + '/' + r['號碼類型'] + '/' + expect, name))
        # C. 空白字符
        for col in HEAD:
            v = r[col]
            if v != v.strip() or '  ' in v or '\u3000' in v or '\t' in v or '\n' in v or '\r' in v:
                issues['C-空白字符'].append((i, f'{col}=[{v[:40]}]', name[:30]))
                break
        # D. 来源链接域名封闭集
        if link:
            try:
                netloc = urlparse(link).netloc.lower()
            except Exception:
                netloc = '?'
            if netloc not in KNOWN_DOMAINS and 'hotfrog' not in netloc:
                issues['D-非常规来源域名'].append((i, netloc, name[:30]))
        elif r['數據源'].strip().lower().find('hotfrog') >= 0:
            pass  # hotfrog 条目必有链接; 无链接的协会条目另查
        # E. 类别完整性
        if not cat:
            issues['E-类别空'].append((i, '', name[:30]))
    return issues


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else 'hk_contacts_main10000.csv'
    rows = load(os.path.join(BASE, 'data', which))
    issues = audit(rows, which)
    total = 0
    for k in sorted(issues):
        v = issues[k]
        total += len(v)
        print(f'== {k}: {len(v)}')
        for i, detail, name in v[:15]:
            print(f'   [{i}] {detail} | {name}')
    print(f'-- {which}: 共 {len(rows)} 条, 问题 {total} 处')
    # 同名多分行统计(合理性参考)
    nc = Counter(re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', r['公司名稱'].lower()) for r in rows)
    multi = sum(1 for v in nc.values() if v > 1)
    print(f'-- 同名多分行(分行/分店特征, 非错误): {multi} 组')


if __name__ == '__main__':
    main()
