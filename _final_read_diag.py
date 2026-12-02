# -*- coding: utf-8 -*-
r"""xxxxxxxxxxxxx/xxxxxx。

xxx、xxx。x 1-10000 xxxxxxxxxxxx、xxxx、xxxx、
xxxxxxxxxxxxxx，xxxxxx，xxxxxxxx，xxxxxxx。

xx：
    python -X utf8 _final_read_diag.py
xx：
    deliverables/_final_read_hits.csv
"""
import csv
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
SRC = os.path.join(OUT, '20261202_10000.csv')
DST = os.path.join(OUT, '_final_read_hits.csv')

_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')


def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')


def norm(s):
    s = dec(s).lower().strip()
    s = re.sub(r'[\s\u00a0()（）\-—.,&/\\]+', '', s)
    s = re.sub(r'(limited|ltd|company|co|inc|corporation|corp|region|rg)', '', s)
    return s


# ---- xxxx/xx（xxx；xxxxxxxxxxx，xxxxx） ----
CN_CONTAINS = [
    'xxxx', 'xxxx', 'mosburger', 'xxx', 'xxx', 'xx', 'heytea',
    'xxxx', 'xxxx', 'xx', 'ruby tuesday', 'xxxx', 'xxxx',
    'xxxx', 'xxxx', 'xxxx', 'xxxx', 'breadtalk', 'xxx', 'xxx',
    'subway', 'pret', 'xxx', 'xxx', 'hotel chocolat', 'm&s café', 'marks&spencer',
    'xxx', 'xxx', 'xxx', 'xxx', 'saint honore', 'sainthonore',
    'xx', 'xx', 'xx', 'xx', 'xx', 'xx', 'xxx', 'xxx', 'xx', 'xx',
    'xxx', 'xxx', 'xxxx', 'xxxx', 'xxxx', 'xxxx', 'shake shack',
    'xxx', 'starbucks', 'xxx', 'xxx', 'mcdonald', 'xxx', 'kfc', 'xxx',
    'pizzahut', 'xxx', 'xxx', 'xxx', 'xxx', 'xx', 'xx', 'xxxx',
    'xxxx', 'häagen-dazs', 'haagen-dazs', 'godiva', 'xxx',
#
    'xxx', 'bacardi', 'xx', 'bosch', 'xxx', 'vtech', 'samsung', 'xx',
    'polo ralph', 'ralph lauren', 'benetton', 'xxx',
]

# ---- xxxx（xxxx / xxxxx；xxxxxxxxx） ----
EN_EXACT = [
    'audemarspiguet', 'chloé', 'chloe', 'coach', 'dolcegabbana', 'esteelauder',
    'levis', 'levistrauss', 'swarovski', 'tissot', 'vacheronconstantin', 'moschino',
    'thombrowne', 'zegna', 'loropiana', 'swatch', 'omega', 'jaegerlecoultre',
    'panerai', 'richardmille', 'ferragamo', 'manoloblahnik', 'montblanc',
    'alexandermcqueen', 'loreal', 'ysl', 'laprairie', 'vans', 'crocs', 'puma',
    'asics', 'oofs', 'belif', 'jaguar', 'simmons', 'xxx', 'bigc', 'graco',
    'rohlig', 'atalengineering', 'atals', 'cpcaji', 'amylum', 'affco', 'kolon',
    'g2000', 'nextsourcing', 'kingboard', 'techtronic', 'leoch', 'taikoo',
    'csl', 'suning', 'emirates', 'hugoboss', 'boss', 'fresh', 'jo malone',
    'jomalone', 'bobbibrown', 'shiseido', 'lancome', 'biotherm', 'sisley',
    'laneige', 'innisfree', 'kenzo', 'isseymiyake', 'hourglass', 'kilian',
    'maisonmargiela', 'clinique', 'sephora', 'xxx',
]

EN_REGEX = re.compile(
    r'\b(mos\s*burger|ruby\s*tuesday|bread\s*talk|subway|pret\s*a\s*manger|'
    r'hotel\s*chocolat|saint\s*honore|sainthonore|shake\s*shack|'
    r'haagen\s*dazs|häagen\s*dazs|godiva|bacardi|bosch|vtech|samsung|'
    r'polo\s*ralph\s*lauren|ralph\s*lauren|benetton|audemars\s*piguet|'
    r'dolce\s*&\s*gabbana|estee\s*lauder|estée\s*lauder|levi\s*strauss|'
    r'vacheron\s*constantin|thom\s*browne|loro\s*piana|jaeger\s*lecoultre|'
    r'richard\s*mille|manolo\s*blahnik|alexander\s*mcqueen|la\s*prairie|'
    r'hugo\s*boss|jo\s*malone|bobbi\s*brown|issey\s*miyake|maison\s*margiela|'
    r'korean\s*beauty|simmons|jaguar|graco|rohlig|atal\s*engineering|'
    r'cpc\s*/?\s*aji|kolon|g2000|kingboard|techtronic|next\s*sourcing|'
    r'emirates|sephora)\b',
    re.I,
)

#
SHORT_EXACT = {
    'boss', 'omega', 'vans', 'crocs', 'puma', 'asics', 'oofs', 'belif',
    'bigc', 'fresh', 'csl', 'coco', 'media', 'pret', 'jaguar', 'samsung',
    'swatch', 'coach', 'chloe', 'chloé', 'zegna', 'montblanc', 'moschino',
    'tissot', 'panerai', 'ferragamo', 'ysl', 'loreal', 'swarovski',
}

#
#
#
#
BROAD_PAIRS = [
    ('xxx', 'xxxxxxxxxxxx'),
    ('toshiba', 'toshiba'),
    ('hitachi', 'hitachieastasia'),
    ('panasonic', 'panasonic'),
    ('coach xx', 'achxx'),
    ('coach', 'ach'),
    ('skechers', 'skechers'),
    ('dyson', 'dyson'),
    ('givenchy', 'givenchy'),
    ('xx', 'taierxxxxxxxx'),
    ('xxx', 'fitachmoniquexxxxxxx'),
]

#
#
#
#
PASS3_FEAT = [
    'omega watches', 'jaeger-lecoultre', 'breitling boutique', 'la mer',
    "kiehl's", 'ysl beauté', 'redvalentino', 'xxxxxx', 'xx',
    'sulwhasoo', 'xxx', 'xxxxxx', 'xxxxxaffairsxx',
]
PASS3_EXACT_NAMES = {
    'mcm', 'mlb', 'gap', 'cos', 'ghd', 'dhc', 'lee', 'tsl', 'dsv', 'oto', 'ok',
}


#
try:
    from _pass2_brand_names import BRAND_EXACT as _PASS2_BRANDS
    PASS2_BRAND_SET = set(_PASS2_BRANDS)
except Exception:
    PASS2_BRAND_SET = set()
try:
    from _pass5_brand_names import PASS5_BRANDS as _PASS5
    PASS2_BRAND_SET |= set(_PASS5)
except Exception:
    pass
try:
    from _pass6_brand_names import PASS6_BRANDS as _PASS6
    PASS2_BRAND_SET |= set(_PASS6)
except Exception:
    pass
#
PASS7_EXACT = {
    'xx(xxxxxx)','xx (xxxxx)','xxxxxxxxxxx (xx)',
    'Bafang Dumpling xxxx','Balmain Paris','Columbia','Blancpain','Bose',
    'Geox Outlet','xxx Baleno','Fortress Kitchen','Fortress','Fortress xx','Broadway',
}
PASS2_BRAND_SET |= PASS7_EXACT


def hit(name):
    n = dec(name).lower()
    nn = norm(name)
#
    if dec(name).strip() in PASS2_BRAND_SET:
        return 'xxxxx:' + dec(name).strip()
#
    for feat in PASS3_FEAT:
        if feat in n:
            return 'xxxxxx:' + feat
    if nn in PASS3_EXACT_NAMES:
        return 'xxxxxx:' + nn
    if n.strip() in PASS3_EXACT_NAMES:  # COS->norm 's' xxx，xxxxxx
        return 'xxxxxx:' + n.strip()
    for w in CN_CONTAINS:
        if w in n or re.sub(r'\s+', '', w) in re.sub(r'\s+', '', n):
            return 'xxx:' + w
    m = EN_REGEX.search(n)
    if m:
        return 'xxxx:' + m.group(0)
    for w in EN_EXACT:
        if w == nn or (len(w) >= 6 and w in nn):
            return 'xxxx:' + w
    if nn in SHORT_EXACT:
        return 'xxxx:' + nn
    for feat, exact_nn in BROAD_PAIRS:
        if feat in n and nn == exact_nn:
            return 'xxxx:' + feat
    return None


def main():
    with open(SRC, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    hits = []
    for i, r in enumerate(rows, 1):
        nm = r.get('companyxx', '')
        why = hit(nm)
        if why:
            hits.append([i, dec(nm), r.get('xx', ''), why, r.get('xsourcexx', '')])
    with open(DST, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['xx', 'companyx', 'xx', 'xxxx', 'xsourcexx'])
        w.writerows(hits)
    print('xx %d x，xx %d x' % (len(rows), len(hits)))
    print('xx ->', DST)
    for h in hits:
        print('%d|%s|%s|%s' % (h[0], h[1], h[2], h[3]))


if __name__ == '__main__':
    main()
