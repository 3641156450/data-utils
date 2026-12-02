# -*- coding: utf-8 -*-
r"""xxxxxxxx：xxxxxxxxxxxx + the regionxxxxxxxx。
xxxxxxxxxxxx，xxxx（xxx/xx/xx/xx/xx/xx/xx/xx）。
xxx「xxxx，xxxx」——xxxxxxxxx，xxxxxx。
"""
import csv, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')

#
BRANDS = r'''
lancome|la mer|estee lauder|estée lauder|clinique|shiseido|xxx|xxx|sk-ii|skii|
kiehl's|kiehls|biotherm|sisley|helena rubinstein|hrxxx|guerlain|xx|xx|
dior|chanel|gucci|prada|versace|burberry|hermes|xxx|xxx|louis vuitton|vuitton|
bottega veneta|celine|fendi|givenchy|balenciaga|saint laurent|yves saint laurent|
loewe|maison margiela|jil sander|balmain|moncler|canada goose|arc'teryx|arcteryx|
the north face|patagonia|columbia|timberland|caterpillar|dr. martens|birkenstock|
ecco|clarks|geox|camper|ferragamo|salvatore ferragamo|church's|loake|barker|
ralph lauren|polo ralph|tommy hilfiger|calvin klein|ck jean|armani|emporio armani|
versace|dolce gabbana|dolce&gabbana|d&g|prada|miumiu|miu miu|coach|michael kors|
kate spade|tory burch|marc jacobs|furla|tods|tod's|hogan|sergio rossi|jimmy choo|
manolo blahnik|christian louboutin|roger vivier|stuart weitzman|james perse|
rolex|patek philippe|vacheron constantin|audemars piguet|omega|longines|tissot|
tag heuer|breitling|iwc|panerai|jaeger|lecoultre|breguet|blancpain|hublot|richard mille|
franck muller|cartier|tiffany|bulgari|bvlgari|van cleef|chopard|piaget|vacheron|
de beers|graff|graham elliot|buccellati|apm monaco|swarovski|pandora|folli follie|
samsung|apple|iphone|ipad|macbook|dyson|bosch|siemens|philips|panasonic|toshiba|
hitachi|sony|lg electronics|sharp|canon|nikon|fujifilm|leica|gopro|bose|sonos|
nike|adidas|puma|asics|new balance|skechers|converse|vans|reebok|under armour|lululemon|
uniqlo|muji|zara|h&m|forever 21|gap inc|topshop|asos|boohoo|shein|
starbucks|mcdonald|kfc|pizza hut|subway|burger king|dominos|domino's|
yoshinoya|sushiro|genki|mos burger|jollibee|haidilao|xxx|haidilao|
'''
#
CN_BRAND = '''
xxx|giordano|bossini|baleno|g2000|textwood|six sixtyeight|6ixty8ight|
xx|sa sa|xx|bonjour|colourmix|xxx|xx|mannings|xxx|watsons|
xxx|xxx|xx|xxx|tsl|xxxx|emperor jewellery|xx|xx|
xx|xx|xx|xx|xx|xxx|xxx|xxx|xx|xx|xxx|xxx|
xxx|xxx|xxx|xxx|xx|xx|xx|xxx|xxx|xx|xxx|
xx|xx|xx|xx|xx|xx|xx|xx|xxx|xxx|xxxx|xxxx|
xxxx|xxxx|xx|xx|parknshop|xx|wellcome|xx|ikea|
xx|xx|fortress|xxx|xxx|broadway|xx|suning|xx|sf express|
'''
def clean_pat(s):
    parts = [p.strip() for p in re.split(r'[|\n]', s) if p.strip()]
    return re.compile('|'.join(re.escape(p) if not p.startswith('\\') else p for p in parts), re.I)
BRAND_RE = clean_pat(BRANDS)
CN_RE = clean_pat(CN_BRAND)
#
EXACT_KEEP = set()  # xxxxxxxx，xxxx

hits = []
for i, r in enumerate(rows, 1):
    nm = dec(r.get('companyxx', '')).strip()
    reasons = []
    m = BRAND_RE.search(nm)
    if m:
        reasons.append('xx:' + m.group(0))
    m2 = CN_RE.search(nm)
    if m2:
        reasons.append('xx:' + m2.group(0))
    if reasons:
        hits.append([i, nm, r.get('xx', ''), ';'.join(reasons), r.get('datasource', '')])
with open(os.path.join(OUT, '_ultimate_hits.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f); w.writerow(['xx','companyx','xx','xx','xsource']); w.writerows(hits)
print('xxxxxx', len(hits), 'x -> _ultimate_hits.csv')
for h in hits:
    print('%d|%s|%s|%s' % (h[0], h[1], h[2], h[3]))
