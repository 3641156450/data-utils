# -*- coding: utf-8 -*-
r"""xxxxxxxxx「xxxxxx」。

xxxx：x import _final_read_diag / _final_read_keep / _v5 / _v6 xxxxxxxxx，
xxxxxxxxxxxx，A / B xxxxxx、xxxxx，xxxxxxxx。
xxxxxxxxxxx，xxxxxxxxx（xx ≠ xxx，xxxxxxx）。

xx：
    python -X utf8 _pass_independent.py A
    python -X utf8 _pass_independent.py B
xx：
    ../_passA_hits.csv  /  ../_passB_hits.csv
"""
import csv, os, re, sys

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
SRC = os.path.join(OUT, '20261202_10000.csv')

_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
def norm(s):
    s = dec(s).lower().strip()
    s = re.sub(r'[\s\u00a0()（）\-—.,&/\\]+', '', s)
    s = re.sub(r'(limited|ltd|company|co|inc|corporation|corp|region|rg)', '', s)
    return s

#
SET_A_CN = [
    'xxx','xxx','xxx','xxx','xxx','xxx','xxx','xxx','xxx',
    'xx','xx','xx','xx','xx','xx','xxx','xxx','xx','xx',
    'xxx','xxx','xxx','xxx','xxx','xxx','xxxx','xxxx',
    'xxx','xxx','xxxx','xxxx','xxx','xxx','xx','xx',
    'xx','xxx','xxx','xxxx','xxxx','xxxx','xxxx','xxxx',
    'xxxx','xxx','xx','xx','xx','xxxx','xx',' maximise','xxxx',
    'xxx','xxx','xxxx','xxxx','xxxx','xxxx',
    'xxxx','xxx','xxx','xx','xxx','xx','xxx','xxxx','xxx',
    'xxx','xxx','xxx','xx','xx','xxxx','xxxx','xx','xx',
]
SET_A_EN = [
    r'starbucks', r'mcdonald', r'kfc\b', r'pizza\s*hut', r'yoshinoya', r'cafe\s*de\s*coral',
    r'fairwood', r'cafeteria', r'maxim\'?s', r'genki\s*sushi', r'sushiro', r'itacho',
    r'h\W*m\W*v', r'louis\s*vuitton', r'\bvuitton\b', r'hermes', r'chanel', r'gucci',
    r'prada', r'\bdior\b', r'versace', r'balenciaga', r'saint\s*laurent', r'\bysl\b',
    r'cartier', r'rolex', r'\bomega\b', r'longines', r'tudor', r'patek\s*philippe',
    r'vacheron', r'jaeger', r'breguet', r'breitling', r'iwc\b', r'panerai',
    r'burberry', r'\bboss\b', r'hugo\s*boss', r'ralph\s*lauren', r'polo\s*ralph',
    r'tom\s*ford', r'jo\s*malone', r'estee\s*lauder', r'la\s*mer', r'clinique',
    r'sephora', r'shiseido', r'sisley', r'lancome', r'biotherm', r'clockwork',
]

#
SET_B_CN = [
    'xxx','xxx','xxxx','xxxx','xx','xxx','xxx','xxx',
    'xx','xx','xxx','xxx','xx','xxx','xxx','スシロー','xx','xx',
    'xx','xx','xx','LG','xx','xx','xx','xx','xx','xx','xxx','xxx',
    'xxx','xxx','xx','xxx','xxx','xx','xx','xxxx',
    'xx','xxxx','xxx','xxx','xx','xx','xx','xxx','xxx',
    'xxxx','xxx','xxx','xxx','xxx','xxx','xxxx','xxxx',
    'xxx','xxx','xx','xxxx','xx','xxx','xxx','xxx','xxxx',
    'xx','xxx','xxx','xxx','xx','xx','xxx','xxxx',
    'xx','xx','xxxx','xx','DHL','UPS','xxx','xxx','xxx','xxx',
    'xxx','xx','xxxxx','xxxx','xx','xx','xxx','xx',
    'xxrealestate','xxrealestate','xxxx','xxxx','xxx','xx21','xx21',
]
SET_B_EN = [
    r'uniqlo', r'\bmuji\b', r'muji\s*grand', r'\baeon\b', r'yoshinoya', r'sushiro',
    r'\bgyu[-\s]*kaku\b', r'samsung', r'\blg\b', r'sony', r'panasonic', r'toshiba',
    r'hitachi', r'siemens', r'philips', r'\bbosch\b', r'vtech', r'dyson', r'\bapple\b',
    r'\bnike\b', r'adidas', r'new\s*balance', r'skechers', r'converse', r'\bpuma\b',
    r'asics', r'valentino', r'versace', r'givenchy', r'bulgari', r'tiffany',
    r'van\s*cleef', r'kiehls|kiehl\'?s', r'lancome', r'estee', r'clinique', r'shiseido',
    r'innisfree', r'sulwhasoo', r'burger\s*king', r'mos\s*burger', r'denny\'?s',
    r'sf\s*express', r'fedex', r'dhl\b', r'\bups\b', r'amazon', r'walmart',
    r'mckinsey', r'\bbain\b', r'boston\s*consulting', r'pwc|pricewaterhouse',
    r'deloitte', r'\bey\b|ernst\s*&\s*young', r'kpmg', r'\bcentaline\b', r'\bmidland\b',
    r'\bhousing\s*authority\b', r'\bhk\s*housing\b',
]

def build(which):
    if which == 'A':
        cn, en = SET_A_CN, SET_A_EN
    elif which == 'B':
        cn, en = SET_B_CN, SET_B_EN
    else:
        raise SystemExit('xx: python _pass_independent.py A|B')
    cn_re = [re.compile(re.escape(w).replace(r'\ ', r'\s*'), re.I) for w in cn]
    en_re = [re.compile(w, re.I) for w in en]
    return cn_re, en_re

def structure_flags(nm, cat):
    """xxxxxxxx（xxxxxxxxx）"""
    flags = []
    n = dec(nm).strip()
    nn = norm(nm)
    if re.search(r'https?://|www\.|\.com|\.rg\b', n, re.I):
        flags.append('xxxx')
    if re.search(r'\\u[0-9a-fA-F]{4}', nm):
        flags.append('unicodexxx')
    if len(re.sub(r'\s+', '', n)) <= 1:
        flags.append('xxx')
    if re.fullmatch(r'[0-9a-zA-Z]{1,3}', n.strip()):
        flags.append('xxxxx')
    return flags

def main():
    which = sys.argv[1].upper() if len(sys.argv) > 1 else 'A'
    cn_re, en_re = build(which)
    rows = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
    hits = []
    for i, r in enumerate(rows, 1):
        nm = r.get('companyxx', '')
        n = dec(nm)
        reasons = []
        for rex in cn_re:
            if rex.search(n):
                reasons.append('xx:' + rex.pattern.replace('\\s*', ' '))
                break
        for rex in en_re:
            if rex.search(n):
                reasons.append('xx:' + rex.pattern)
                break
        for f in structure_flags(nm, r.get('xx', '')):
            reasons.append('xx:' + f)
        if reasons:
            hits.append([i, n, r.get('xx', ''), ';'.join(reasons), r.get('xsourcexx', '')])
    dst = os.path.join(OUT, '_pass%s_hits.csv' % which)
    with open(dst, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['xx','companyx','xx','xxxx','xsourcexx'])
        w.writerows(hits)
    print('[PASS %s] x %d x，xx %d x -> %s' % (which, len(rows), len(hits), dst))
    for h in hits:
        print('%d|%s|%s|%s' % (h[0], h[1], h[2], h[3]))

if __name__ == '__main__':
    main()
