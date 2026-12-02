# -*- coding: utf-8 -*-
r"""xxxxxxxxxxxx（10000 xxxxxxx）。

xxxxxxx：xxxxx/publiccoxxxxxxxxxxxxxxxx，
xxxxxxxxx、xxxx、xxxxxxxxx。

xxxx：
  V6_KEEP     —— xxxx，xxxxxx
  V6_EXACT    —— xxxxxxx（130 x，xxxxxx，xxx）
  V6_CONTAINS —— xxxxx/xxx，xxx，xxxxxxxxx
  V6_REGEX    —— xxxxxxx
"""
import re

from _v6_exact_generated import V6_EXACT

_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')


def norm(s):
    s = _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
    return s.lower().strip()


# ---------- xx：xxxxx，xxxxxx ----------
V6_KEEP = [
#
    'xxxxxxxxx',
#
    'coco espresso', 'coco soup', 'coconut-soup', 'cocopig', 'coco-tex',
    'rococo', 'cocoonmoon', 'incoco', 'king of coconut', 'xx green coconut',
#
    'pici pasta bar taikoo place', 'blue bottle (taikoo)',
#
    'worldwide computer services limited - wcsl hong kong cyberport',
    'wcsl xxx - xxxxxaffairs',
#
    'mediastar technology limited', 'mediabox',
#
    'sunday pc xxxx', 'xxxxxx',
#
    'skincare centre', 'skincare center',
]


# ---------- xxxxxx：xxxxxxxxxxx ----------
#
V6_CONTAINS = [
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
    ('cocoxxx', 'xxxxxx(xxxx)'),
#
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
#
    ('g2000', 'publiccoxxxx'),
    ('levi strauss', 'xxxxxx'),
    ('next sourcing', 'xxpubliccoxxxx'),
    ('kingboard', 'publiccoxx(xx)'),
    ('techtronic', 'publiccoxx(xx)'),
    ('leoch', 'publiccoxx(xx)'),
    ('suning', 'publiccoxxxx(xxxx)'),
    ('emirates', 'xxxxcompany'),
    ('taikoo sugar', 'publiccoxx(xx)'),
    ('taikoo asian motors', 'publiccoxx(xx)'),
    ('csl shop', 'publiccoxxxx'),
#
    ('consulting', 'xxcompanyxxx'),
    ('consultancy', 'xxcompanyxxx'),
    ('xx', 'xxcompanyxxx'),
    ('design studio', 'xxxxxxxx'),
    ('creative group', 'xxcompanyxxx'),
    ('advertising', 'xxcompanyxxx'),
    ('david m k wong', 'accountantxxx'),
    ('nouvelle consultancy', 'xxcompanyxxx'),
    ('alan to ai', 'xxcompanyxxx'),
    ('icome tosee multimedia', 'xxxxxxxxx'),
#
    ('compaq', 'xxxxxx'),
    ('legend computer', 'xxxxxx(xx)'),
    ('breguet', 'xxxxxxxx'),
    ('hutchison telecom', 'publiccoxxxx'),
    ('hutchison communications', 'publiccoxxxx'),
#
]

V6_REGEX = []


def hit_reason(name):
    """xx (xx, xxx) x None。"""
    n = norm(name)
    for k in V6_KEEP:
        if norm(k) in n:
            return None
    if n in V6_EXACT:
        return (V6_EXACT[n], '<xx>')
    for kw, why in sorted(V6_CONTAINS, key=lambda x: -len(x[0])):
        if norm(kw) in n:
            return (why, kw)
    for rx, why in V6_REGEX:
        if rx.search(n):
            return (why, rx.pattern)
    return None
