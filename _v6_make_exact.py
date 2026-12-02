# -*- coding: utf-8 -*-
r"""xxxxxxxxxxxxxxxxxx（xxxxxxx）。"""
import csv
import os
from collections import OrderedDict

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
HITS = os.path.join(OUT, '_v6_probe_hits.csv')

#
WORD_REASON = OrderedDict([
    ('xx', 'publiccoxxxx(xxxx)'),
    ('xx', 'publiccoxxxx(xxxx)'),
    ('xxxx', 'publiccoxxxx(xxxx)'),
    ('xxxxxx', 'publiccoxxxx(xxxx)'),
    ('xxx', 'publiccoxxxx(xxxx)'),
    ('xx', 'xxxxxx(xxxx)'),
    ('mos burger', 'xxxxxx(xxxx)'),
    ('xxxx', 'xxxxxx(xxxx)'),
    ('xxxx', 'publiccoxxxx(xxxx)'),
    ('xxx', 'publiccoxxxx(xxxx)'),
    ('xxx', 'xxxxxx(xxxx)'),
    ('pret a manger', 'xxxxxx(xxxx)'),
    ('shake shack', 'xxxxxx(xxxx)'),
    ('xx', 'publiccoxxxx(xxxx)'),
    ('gucci', 'xxxxxx'),
    ('guerlain', 'xxxxxxx'),
    ('helena rubinstein', 'xxxxxxx'),
    ('hourglass', 'xxxxxxx'),
    ('issey miyake', 'xxxxxx'),
    ('kenzo', 'xxxxxx'),
    ('kilian', 'xxxxxxx'),
    ('kodak', 'xxxxxxxx'),
    ('loccitane', 'xxxxxxx'),
    ("l'occitane", 'xxxxxxx'),
    ('longchamp', 'xxxxxx'),
    ('longines', 'xxxxxx'),
    ('m.a.c', 'xxxxxxx'),
    ('maison margiela', 'xxxxxx'),
    ('michael kors', 'xxxxxx'),
    ('mioggi', 'publiccoxxxx'),
    ('giorgio armani', 'xxxxxx'),
    ('armani', 'xxxxxx'),
    ('jo malone', 'xxxxxxx'),
    ('jimmy choo', 'xxxxxx'),
    ('tommy hilfiger', 'xxxxxx'),
    ('chopard', 'xxxxxx'),
    ('arabica', 'xxxxxx'),
    ('caviar house', 'xxxxxxxx'),
    ('prada', 'xxxxxx'),
    ('chanel', 'xxxxxx'),
    ('tom ford', 'xxxxxxx'),
    ('burberry', 'xxxxxx'),
    ('estee lauder', 'xxxxxxx'),
    ('shiseido', 'xxxxxxx'),
    ('laneige', 'xxxxxxx'),
    ('innisfree', 'xxxxxxx'),
    ('lancome', 'xxxxxxx'),
    ('biotherm', 'xxxxxxx'),
    ('bobbi brown', 'xxxxxxx'),
    ('sisley', 'xxxxxxx'),
    ('g2000', 'publiccoxxxx'),
    ('levi strauss', 'xxxxxx'),
    ('next sourcing', 'xxpubliccoxxxx'),
    ('kingboard', 'publiccoxx(xx)'),
    ('techtronic', 'publiccoxx(xx)'),
    ('leoch', 'publiccoxx(xx)'),
    ('suning', 'publiccoxxxx(xxxx)'),
    ('emirates', 'xxxxcompany'),
    ('consulting', 'xxcompanyxxx'),
    ('consultancy', 'xxcompanyxxx'),
    ('xx', 'xxcompanyxxx'),
    ('design studio', 'xxxxxxxx'),
    ('creative group', 'xxcompanyxxx'),
    ('advertising', 'xxcompanyxxx'),
    ('xxxxxx', 'xxxxcompany'),
    ('alan to ai', 'xxcompanyxxx'),
    ('david m k wong', 'accountantxxx'),
    ('nouvelle consultancy', 'xxcompanyxxx'),
])

#
EXACT_FIX = OrderedDict([
    ('cocoxxx(xxxxx)', 'xxxxxx(xxxx)'),
    ('cocoxxx (xxx)', 'xxxxxx(xxxx)'),
    ('taikoo sugar ltd', 'publiccoxx(xx)'),
    ('taikoo asian motors ltd', 'publiccoxx(xx)'),
    ('fresh', 'xxxxxxx'),
    ('csl shop cslxxx', 'publiccoxxxx'),
    ('icome tosee multimedia studio', 'xxxxxxxxx'),
])


def main():
    with open(HITS, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    picked = OrderedDict()
    for r in rows:
        why = WORD_REASON.get(r['xxx'])
        if why:
            picked[r['companyx'].strip().lower()] = why
    for n, why in EXACT_FIX.items():
        picked[n.lower()] = why
    print('xxxxxx %d x' % len(picked))
    target = os.path.join(BASE, '_v6_exact_generated.py')
    with open(target, 'w', encoding='utf-8') as f:
        f.write('# -*- coding: utf-8 -*-\n')
        f.write('"""x _v6_make_exact.py xxxxxxxx，xxxxxxx。"""\n')
        f.write('V6_EXACT = {\n')
        for n, why in sorted(picked.items()):
            f.write('    %r: %r,\n' % (n, why))
        f.write('}\n')
    print('->', target)


if __name__ == '__main__':
    main()
