# -*- coding: utf-8 -*-
r"""xxxxxxxxxxxxx（10000 xxxxxxx）。

xx：xx「xxxxxxxxxxx，xxxxxxx」+ xxxxxxx
「listed/xxxxxxx」。

xxxxx，xxxx：
  V5_KEEP     —— xxxxx，xxxxx（xxxxxxxxx）
  V5_EXACT    —— xxxx（xxx lower xx），xxxxx/xx/xx/xxxx
  V5_CONTAINS —— xxx，xxxxxxxxxxxxxxxxx
"""
import re

_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')


def norm(s):
    s = _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
    return s.lower().strip()


# ---------- xx：xxxxx，xxxxxx ----------
V5_KEEP = [
    'xxxx', 'xxxx', 'xxxx', 'xxxx',
    'tom lee music', 'artus piano',
    '23theatrexxxxxx', 'xxxxxx', 'xxxxxx',
    'xxxxx', 'xxxxxxxx', 'xxxxxx', 'xxxxxxcompany',
    'inversion fitness equipment', 'xxxxxxx',
    'dr. car servicing', 'dr. so restaurant',
    'food court', 'xxxxxx',
    'xxx rich kitchen',
#
    'xxx',              # xxxx，xxxxxx
    'xxxxxxxx',      # xxx，"xxx"xxx
    'hui lau shan food manufacturing',  # xxmfgx，xx
    'wellness living xxxx',  # xxxxxxxxxx，xxxxxx
    'gp party',            # xxxxxxx，xxxxx
    'tattooart studio',    # xxxxx，xxxx
    'skincare centre',     # xxxxx，xxxxxx
    'skincare center',
    'xxx',              # xxxxx
#
    'xxxx', 'the regionxxcompany', 'the regionxxxxxxx', 'the regionxxxx',
    'xxxxx', 'xxxxxx', 'xxxxxxx', 'xxxxxx',
]


# ---------- xxxxxx（xxx / xx / xx / xxxx） ----------
V5_EXACT = {
#
    'the region': 'xxxPOI',
    'xx': 'xxxPOI',
    'xx': 'xxxPOI',
    'xxx': 'xxxPOI',
    'xxx': 'xxxPOI',
    'xxxxxx': 'xxxPOI',
    'xx': 'xxxPOI',
    'xxxxx': 'xxxPOI',
    'xxxxxx': 'xxPOI',
    'xxxx': 'xxxPOI',
    'xxx': 'xxxPOI',
    'gima street': 'xxxPOI',
    'pan chung village': 'xxPOI',
    'xxx': 'xxxPOI',
    'xxx': 'xxxPOI',
    'kong chai': 'xx/xxx',
#
    'xxx': 'xx/xxx',
    'dragon centre': 'xxx',
    'trinity towers': 'xxx',
    'manor centre': 'xxx',
    'the ascent': 'xxx',
    'xxxxx5xxxxx': 'xxxxx',
    'xxxxxx': 'xxx',
    'xxxx': 'xxx',
    'xxxxx': 'xxx',
    'xxxx': 'xxx',
    'wing hing building': 'xxx',
    'kwong fuk commercial centre': 'xxxxxxx',
    'fu shin shopping centre': 'xxx',
    'xxxx': 'xxx',
    'xxxxx': 'xxx',
    'xxxxxx': 'xxx',
    'xxxx': 'xxx',
    'minna mall': 'xxx',
    'tai po plaza': 'xxx',
    'tai po mega mall': 'xxx',
    'tai po centre': 'xxx',
    'tai po central town square': 'xxx',
    'tai yuan shopping centre': 'xxx',
    'fortune plaza': 'xxx',
    'jade plaza': 'xxx',
    'the brick museum': 'xxxxxx',
    'xxxx': 'xxx',
    'xxxxxx': 'xxx',
    'lakeview garden': 'xxx',
    'grand palisades': 'xxx',
    'parc versailles': 'xxx',
    'xxxx': 'xxx',
    'eightland gardens': 'xxx',
    'apm': 'xxxAPM',
    '618xxx': 'xxxxx',
    'xxxxxx': 'xxxxPOI',
    'xxxxxxx': 'xxxxPOI',
    'xxxxxx': 'xxxxPOI',
    'xxxxxxxxxxx': 'xxxxxxx',
    'xxxx fung tak commercial centre': 'xxx',
    'xxxxaffairsxx': 'xxxxxxx',
    'xxx': 'xx/xxx',
#
    'xxxxxx': 'xxxxxx',
    'starphire hotel': 'xxxxxx',
    'xxxx': 'xxxxxx',
    'bridal tea house hotel': 'xxxxxx',
    'metroplace olympic hotel': 'xxxxxx',
    'xxxx': 'xxxxxx',
    'xxxx': 'xxxxxx',
    'tai po inn': 'xxxxxx',
    'mkxx hotel mk': 'xxxxxx',
    'xxxx epoch hotel': 'xxxxxx',
    'xxxxxx iclub mong kok hotel': 'xxxxxx',
    'the regionxxxxxx dorsett kai tak': 'xxxxxx',
    'xxxxx the ind hotel': 'xxxxxx',
    'iw hotel': 'xxxxxx',
    'hotel mk': 'xxxxxx',
#
    'csl': 'publiccoxxxx',
    'csl shop': 'publiccoxxxx',
    'hkt': 'publiccoxxxx',
    'kfc': 'xxxxxx',
    'lg': 'xxxxxx',
    'daiso': 'xxxxxx',
    'nike': 'xxxxxx',
    'nike store': 'xxxxxx',
    'baleno': 'publiccoxxxx',
    'xxx': 'publiccoxxxx',
    'asus': 'xxxxxx',
    'asus store': 'xxxxxx',
    'asus rog pro shop': 'xxxxxx',
    'new era cap': 'xxxxxx',
    'fila': 'xxxxxx',
    'gu': 'xxxxxx',
    'salomon': 'xxxxxx',
    'garmin': 'xxxxxx',
    'muji': 'xxxxxx',
    'xxxx': 'xxxxxx',
    'ikea': 'xxxxxx',
    'xxxx': 'xxxxxx',
    'xxxx': 'publiccoxxxx',
    'xxxxxx': 'publiccoxxxx',
    'best mart 360° xx 360°': 'publiccoxxxx',
    'owndays xxxxx uptown plaza': 'xxxxxx',
    'jins': 'xxxxxx',
}

# ---------- xxxxx（xxxxx / xxxxxxx） ----------
V5_CONTAINS = [
#
    ('xxx', 'publiccoxxxx'),
    ('xx', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('prince jewellery', 'publiccoxxxx'),
    ('portuguese jewellery', 'publiccoxxxx'),
    ('just gold', 'publiccoxxxx'),
#
    ('xx', 'publiccoxxxx'),
    ('tai hing', 'publiccoxxxx'),
    ('cafe de coral', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('haidilao', 'publiccoxxxx'),
    ('xxxx', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('ippudo', 'publiccoxxxx'),
    ('xx', 'publiccoxxxx'),
    ('pizzaexpress', 'publiccoxxxx'),
    ('pizza express', 'publiccoxxxx'),
    ('caltex', 'publiccoxxxx'),
#
#
    ('smartone', 'publiccoxxxx'),
    ('1o1o', 'publiccoxxxx'),
    ('pccw', 'publiccoxxxx'),
    ('xxxx', 'publiccoxxxx'),
    ('new balance', 'xxxxxx'),
    ('adidas', 'xxxxxx'),
    ('uniqlo', 'xxxxxx'),
    ('mcdonald', 'xxxxxx'),
    ('xxx', 'xxxxxx'),
    ('mccafe', 'xxxxxx'),
    ('starbucks', 'xxxxxx'),
    ('xxx', 'xxxxxx'),
    ('subway', 'xxxxxx'),
    ('xxxx', 'publiccoxxxx'),
    ('pepper lunch', 'publiccoxxxx'),
    ('gyu-kaku', 'publiccoxxxx'),
    ('xx gyu-kaku', 'publiccoxxxx'),
    ('gyu shige', 'publiccoxxxx'),
    ('xx', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('xxxx', 'publiccoxxxx'),
    ('ajisen', 'publiccoxxxx'),
    ('xxxxx', 'publiccoxxxx'),
    ('bar pacific', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('hui lau shan', 'publiccoxxxx'),
    ('xxx', 'xxxxxx'),
    ('tiger sugar', 'xxxxxx'),
    ('gong cha', 'xxxxxx'),
    ('coco fresh tea', 'xxxxxx'),
    ('sharetea', 'xxxxxx'),
    ('xxx', 'xxxxxx'),
    ('happy lemon', 'xxxxxx'),
    ('xxxx', 'xxxxxx'),
    ('comebuytea', 'xxxxxx'),
    ('xxxxxxx', 'xxxxxx'),
    ('xxxx', 'publiccoxxxx'),
    ('chung hwa book', 'publiccoxxxx'),
    ('xaffairsxxx', 'publiccoxxxx'),
    ('massimo', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('watsons', 'publiccoxxxx'),
    ('xx', 'publiccoxxxx'),
    ('mannings', 'publiccoxxxx'),
    ('xx', 'publiccoxxxx'),
    ('xx', 'publiccoxxxx'),
    ('bonjour', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('xx', 'publiccoxxxx'),
    ('xx', 'publiccoxxxx'),
    ('xiaomi', 'publiccoxxxx'),
    ('xx', 'publiccoxxxx'),
    ('huawei', 'publiccoxxxx'),
    ('xx', 'publiccoxxxx'),
    ('lenovo', 'publiccoxxxx'),
    ('xxxx', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('xxx', 'publiccoxxxx'),
    ('marathon sports', 'xxxxxxxx'),
    ('sports card hong kong store', 'xxxxxxxx'),
    ('toys r us', 'xxxxxx'),
    ('7-eleven', 'xxxxxx'),
    ('circle k', 'xxxxxx'),
#
    ('certified public', 'accountantx'),
    ('acctnts', 'accountantx'),
    ('accountants', 'accountantx'),
    ('auditor', 'xxxx'),
    ('taxation', 'xxxx'),
    ('bookkeep', 'xxxx'),
    ('consultants', 'xxcompany'),
    ('& associates', 'xxx'),
    ('xxxxxxxxxxx', 'xxxxcompany'),
    ('xxxxxxxx', 'xxxxcompany'),
    ('talentopia', 'xx/xxxx'),
    ('a.c.j international recruitment', 'xxxx'),
    ('businesspro service', 'xxxxxxx'),
    ('adrivexxx', 'xxxxxx'),
    ('adxxxxx', 'xxxxxx'),
#
    ('xxxx', 'xxxxxxx'),
    ('music center', 'xxxxxxx'),
    ('anthelion music studio', 'xxxxx'),
    ('leisure music center', 'xxxx'),
    ('cadenza musicland', 'xxxx/xx'),
    ('lotte music', 'xxxx/xx'),
    ('epiphany music', 'xxxx'),
    ('hong kong chinese and western music', 'xxxxxxx'),
    ('little prince art', 'xxxxx'),
    ('big hose art workshop', 'xxxxxxxx'),
    ('lax art workshop', 'xxxxxxxx'),
    ('art workshop', 'xxxxxxxx'),
#
    ('art painting', 'xxxxx'),
    ('paint in sense art studio', 'xxxxx'),
    ('xxxxxx', 'xxxxxxxx'),
    ('xxxx', 'xxxxxxxx'),
    ('xxx', 'xxxxxxxx'),
    ('joyful art', 'xxxxxxxx'),
    ('drawaholic', 'xxxxx'),
    ('artswalker', 'xxxxxxxx'),
    ('diy-xxx', 'xxxxxxx'),
    ('pikabox', 'xx/xxxxxx'),
    ('gp party', 'xxxx/xxx'),
    ('kids leaderland', 'xxxxxxx'),
    ('xxxx', 'xxxxxxx'),
    ('west 9 zone kids', 'xxxxxxx'),
    ('kiddie kloud', 'xxxxxxx'),
    ('baby.brain', 'xxxxxxx'),
    ('kmearlychildhood', 'xxxxxxx'),
    ('sky rink', 'xxxxxx'),
    ('tutorial', 'xxeducationxx'),
    ('xx', 'xxeducationxx'),
#
    ('wellness centre', 'xxxxxx'),
    ('wellness living', 'xxxxxx'),
    ('healing', 'xx/xxxxx'),
    ('xx', 'xxxxxxx'),
    ('xx', 'xxxxxxx'),
    ('xx', 'xxx/xxxx'),
    ('medicentre', 'medscixxxx'),
    ('medical', 'medicalxx'),
    ('clinic', 'clinic'),
    ('clinic', 'clinic'),
    ('dentist', 'dentistclinic'),
    ('dentist', 'dentistclinic'),
    ('dentist', 'dentistclinic'),
    ('clinic', 'clinic'),
    ('pharmacy', 'pharmacy'),
    ('pharmacy', 'pharmacy'),
    ('pharmacy', 'pharmacy'),
    ('hospital', 'hospital'),
    ('hospital', 'hospital'),
    ('medxxx', 'medscixx'),
    ('medscixx', 'medscixx'),
    ('skincare centre', 'xxxxxx'),
    ('skincare center', 'xxxxxx'),
    ('xxx', 'xxxxxx'),
    ('xxxx', 'xx/xxxx'),
    ('xxx', 'xxxxxx'),
    ('xxx', 'xxxxxx'),
#
    ('church', 'religionxx'),
    ('church', 'religionxx'),
    ('church', 'religionxx'),
    ('temple', 'religionxx'),
    ('xx', 'religionxx'),
    ('association', 'associationxxx'),
    ('association', 'associationxxx'),
    ('association', 'associationxxx'),
    ('government', 'governmentxx'),
    ('government', 'governmentxx'),
    ('legco', 'governmentxx'),
    ('councilloroffice', 'governmentxx'),
    ('xxxx', 'governmentxxxx'),
    ('xx', 'xxxxxxxxx'),
    ('xxxx', 'xxxxxx'),
    ('xxxx', 'xxxxxxx'),
    ('videotage', 'xxxxxx'),
    ('geneharbor', 'xxx'),
    ('xxxx', 'xx/finance'),
]

#
V5_REGEX = [
    (re.compile(r'\besso\b'), 'publiccoxxxx'),
    (re.compile(r'\bart\s+studio\b'), 'xxxxx'),
]


def hit_reason(name):
    """xx (xx, xxx) x None。"""
    n = norm(name)
    for k in V5_KEEP:
        if norm(k) in n:
            return None
    if n in V5_EXACT:
        return (V5_EXACT[n], '<xx>')
    for kw, why in sorted(V5_CONTAINS, key=lambda x: -len(x[0])):
        if norm(kw) in n:
            return (why, kw)
    for rx, why in V5_REGEX:
        if rx.search(n):
            return (why, rx.pattern)
    return None
