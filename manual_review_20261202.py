# -*- coding: utf-8 -*-
"""xxxxxx: xxxxxxxxxx, xxxxxxxxxx.
xxxxxxx. xx:
  1. R3 xx(xxxx/xxx/xx8xphone)
  2. xxxxxxxx(x ban_rules xxx)xxxxxxxxx
  3. xxxxxxx(xx/xxxx/governmentxxxxxx)
  4. xxxxxxxx(xxx/xx/xxxxxxxxxxxx)
  5. xx/xx/emailxxx
xx: python -X utf8 manual_review_20261202.py [--input CSV]
"""
import argparse, csv, os, re, sys
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import ban_rules
from suppression_filter import phone8

#
BLIND = {
    'medical': r'dentist|xx|clinic|clinic|hospital|hospital|pharmacy|pharmacy|xx|xx|xx|xxxx|xmed|xx|medaffairs|xx|xxxx',
    'education': r'xx|xx|xx|xx|kindergarten|xxx|university|university|xx|xx|xx|xx|training|training|education|xx|xx|xxschool|music academy|xxcollege',
    'law': r'lawyer|lawyer|xlawyer|law|court|court|xx|xx|xx|xx',
    'religion': r'church|church|church|temple|temple|xx|xx|xx|xxx|xx|church| temple',
    'finance': r'bank|bank|insurance|insurance|securities|securities|investment|investment|credit|credit|xxxx|xxxx|xaffairs|xx|finance|financ|wealth',
    'government': r'government|legco|legco|councillor|councillor|xxx|xxx|xx|xx|xxx|xxx|customs|xx|immigration|xaffairsx',
    'association': r'association|association|fundx|fundx|xx|xx|chamber|chamber|xx|xx|xx|xx|total association',
    'publicco': r'xx|xx|xx|xx|ltdcompany.*publicco|xxx|xxx|xxx',
    'funeral': r'xx|xx|x|xx|xx|xx|xx',
    'securitiesxx': r'xx|xx|xx|xx|xaffairsxx|xxxx|xx',
    'realestate': r'realestate|realestate|xx|xx|xx|xx|xxxx|xx|xxx|xx',
    'secretarycompany': r'secretary|secretary|companyxx|companyxx|secretaryxaffairs|secretaryxx',
    'yellowpages/xsource': r'yp\.com\.rg|mingluji|siteG|siteH|yellowpage|yellowpages|yellowpages|data\.gov\.rg',
}
KEEP_SAMPLES = re.compile(r'xx|xxxx|governmentxx|governmentxx|xxxx|xxx|xxcollege')


def name_norm(s):
    """xxxxx: xxx/xx/xxcompanyxx, xxxxxxxx."""
    s = (s or '').lower()
    s = re.sub(r'[\s()（）\-—&.,]', '', s)
    s = re.sub(r'(ltdcompany|xxltdcompany|limited|ltd|company|co|rg|hosk)', '', s)
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', default=os.path.join(BASE, 'rescreen_kept_20261202.csv'))
    args = ap.parse_args()
    rows = list(csv.DictReader(open(args.input, encoding='utf-8-sig')))
    print(f'xxxx {len(rows)} x\n')

#
    print('===== 1. R3 xxxx =====')
    short = [r for r in rows if len((r.get('companyxx') or '').strip()) < 2]
    embed = [r for r in rows if re.search(r'https?://|www\.|\.com|\.rg', r.get('companyxx', ''), re.I)]
    digit = [r for r in rows if re.search(r'(?<!\d)\d{8}(?!\d)', r.get('companyxx', ''))]
    nophone = [r for r in rows if not phone8(r.get('phone', ''))]
    print(f'xxx {len(short)} | xxxx {len(embed)} | xx8xphone {len(digit)} | phonex {len(nophone)}')
    for r in (short + embed + digit + nophone)[:8]:
        print(f'   xxxx: {r.get("companyxx","")[:40]!r} {r.get("phone","")}')

#
    print('\n===== 2. xxxxxxxxx(xban_rulesxx, xxxxxxx/xx) =====')
    blind_hits = defaultdict(list)
    for r in rows:
        name = r.get('companyxx', '')
        for cat, pat in BLIND.items():
            m = re.search(pat, name, re.I)
            if m:
                blind_hits[cat].append((name, m.group(0), r.get('phone', '')))
    for cat in BLIND:
        hits = blind_hits.get(cat, [])
        print(f'  {cat:8} xx {len(hits):4}', end='')
#
        if hits:
            print('  xx:', [(n[:24], t) for n, t, _ in hits[:4]])
        else:
            print()

#
    print('\n===== 3. xxxxxxx(xxx) =====')
    keep_hits = [(r.get('companyxx', ''), r.get('phone', '')) for r in rows
                 if KEEP_SAMPLES.search(r.get('companyxx', ''))]
    print(f'xxxxxxxxxxx {len(keep_hits)} x:')
    for n, p in keep_hits[:25]:
        print(f'   {n[:46]} | {p}')

#
    print('\n===== 4. xxxxxxxx(xxx/xx/xx) =====')
    g = defaultdict(list)
    for r in rows:
        nk = name_norm(r.get('companyxx', ''))
        if nk and len(nk) >= 3:
            g[nk].append((r.get('companyxx', ''), phone8(r.get('phone', ''))))
    multi = {k: v for k, v in g.items() if len(v) > 1}
    print(f'xxxxxxx {len(multi)} | xxx {sum(len(v) for v in multi.values())}')
    for k, v in list(multi.items())[:15]:
        print(f'   {k[:24]!r} -> {[(n[:20], p) for n, p in v[:4]]}')

#
    print('\n===== 5. xx/xx/emailxxx =====')
    cats = Counter((r.get('xx') or '').strip() for r in rows)
    print('xx top15:')
    for c, n in cats.most_common(15):
        print(f'   {n:5}  {c[:40]}')
    seg = Counter((phone8(r.get('phone', '')) or '?')[0] for r in rows)
    print('xxxx:', dict(sorted(seg.items())))
    maildom = Counter()
    no_mail = 0
    for r in rows:
        m = (r.get('email') or '').strip()
        if not m:
            no_mail += 1
        elif '@' in m:
            maildom[m.split('@')[-1].lower()] += 1
    print(f'emailx {no_mail} / x {len(rows)-no_mail} | x top8:', maildom.most_common(8))


if __name__ == '__main__':
    main()
