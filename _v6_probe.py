# -*- coding: utf-8 -*-
r"""xxxxxxxx：xxxxxx，xxxx。
xxxxxxxxxxxxxxxxx + xxxx，xxxxxxx。
"""
import csv
import os
import re
import sys
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
OUT = os.path.abspath(os.path.join(BASE, '..'))
CSV = os.path.join(OUT, '20261202_10000.csv')
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')


def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '').lower()


#
GROUPS = {
    'A_xxxxxx': [
        'xx', 'xx', 'xxxx', 'xxxxxx', 'xxx', 'xx', 'mos burger',
        'xxxx', 'xxxx', 'xxx', 'xxx', 'pret a manger', 'shake shack',
        'xx', 'xxx', 'xxx', 'xxx', 'xxx', 'xxx', 'xxx',
        'xxx', '_table_top_placeholder_', 'xx', 'xx', 'xx', 'xxxx',
        '85xc', ' CoCo', 'cocoxx', 'xxx', 'xxxxx', 'xx', 'xxx',
        'xxx', 'xxxxx', 'xxx', 'xx', 'xx', 'xxx', 'xxxx',
        'xxx', 'xxxxx', 'xx', 'xxxx', 'xxx', 'xxx',
    ],
    'B_xxxxxxx': [
        'gucci', 'guerlain', 'helena rubinstein', 'hourglass', 'issey miyake',
        'kenzo', 'kilian', 'kodak', 'loccitane', "l'occitane", 'longchamp',
        'longines', 'm.a.c', 'mac cosmetics', 'maison margiela', 'michael kors',
        'mioggi', 'giorgio armani', 'armani', 'jo malone', 'jimmy choo',
        'tommy hilfiger', 'chopard', 'arabica', 'caviar house', 'prada',
        'versace', 'dior', 'chanel', 'louis vuitton', 'hermes', 'burberry',
        'estee lauder', 'shiseido', 'laneige', 'innisfree', 'lancome',
        'clarins', 'biotherm', 'kiehls', 'fresh ', 'nars', 'tom ford',
        'bobbi brown', 'benefit', 'clarisonic', 'guerlain', 'sisley',
    ],
    'C_xxxxpublicco': [
        'g2000', 'levi strauss', 'next sourcing', 'xx', 'kingboard', 'xx',
        'taikoo', 'xx', 'techtronic', 'xxx', 'xx', 'leoch',
        'david m k wong', 'nouvelle consultancy', 'alan to ai', 'xxxxxx',
        'xxxx', 'xx', 'xxx', 'xx', 'xx', 'xxx', 'xxrealestate',
        'xxx', 'xxxx', 'xxxx', 'xx', 'xx', 'xxxx',
        'xx', 'xxxx', 'xx', 'xx', 'xxx', 'dfs ', 'cdf',
    ],
    'D_xxxxmedia': [
        'consulting', 'consultancy', 'xx', 'xx', 'accounting', 'accountant',
        'accountantxxx', 'accountantx', 'design studio', 'creative group',
        'production house', 'advertising', 'public relations', 'pr agency',
        'media ', 'media', 'media', 'law firm', 'lawyerx', 'lawyerxxx',
    ],
    'E_xxbankxx': [
        'emirates', 'airline', 'xx', 'cathay', 'xx', 'xx', 'dragonair',
        'singapore airlines', 'qatar airways', 'british airway', 'air china',
        'bank', 'bank', 'bank', 'hsbc', 'xx', 'xx', 'hang seng',
        'xx', 'chartered', 'xx', 'xxbank', 'xx', 'citibank',
        'insurance', 'insurance', 'insurance', 'pccw', 'csl', 'smartone', '3 rg',
        'suning', 'xx',
    ],
    'F_xxxxxxx': [
        ' shopping centre', ' shopping center', ' plaza', ' mall', ' centre',
        ' center', ' building', ' tower', 'xxxx', 'xx', 'xx', 'xx',
        'xx', 'xx', 'xx', 'hotel', 'inn', 'hostel', 'residence',
    ],
}


def main():
    with open(CSV, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    names = [dec(r.get('companyxx', '')) for r in rows]
    print('xxxxx %d x' % len(rows))
    allhit = {}
    for g, words in GROUPS.items():
        print('\n===== %s =====' % g)
        cnt = Counter()
        for w in words:
            v = w.strip().lower()
            if not v or 'placeholder' in v:
                continue
            idxs = [i for i, n in enumerate(names) if v in n]
            if idxs:
                cnt[w] = len(idxs)
                allhit[w] = set(idxs)
        for w, c in cnt.most_common():
            print('  %-28s %d' % (w, c))
        print('  xxxxxx %d' % len(set().union(*allhit.values())) if allhit else '  xx 0')

    out = os.path.join(OUT, '_v6_probe_hits.csv')
    with open(out, 'w', encoding='utf-8-sig', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['xx', 'companyx', 'xx', 'xxx', 'xsource'])
        for w in sorted(allhit):
            for i in sorted(allhit[w]):
                r = rows[i]
                wr.writerow([i + 1, names[i], r.get('xx', ''), w, r.get('datasource', '')])
    print('\nxxxx -> %s (%d x, xxxxxx)' % (out, sum(len(v) for v in allhit.values())))


if __name__ == '__main__':
    main()
