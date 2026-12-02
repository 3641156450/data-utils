# -*- coding: utf-8 -*-
r"""终极广谱品牌扫描：把所有品类的知名国际品牌 + 香港本地连锁一网打尽。
不复用前面任何轮次的词表，独立列全（化妆品/服装/珠宝/钟表/运动/餐饮/家居/电子）。
设计为「宁可多报，人工再核」——命中后逐条人工判定，误伤加入豁免。
"""
import csv, os, re
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
rows = list(csv.DictReader(open(os.path.join(OUT, '20261202_10000.csv'), encoding='utf-8-sig')))
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')

# 各品类国际品牌（词边界，避免子串误伤）；中文连锁用包含
BRANDS = r'''
lancome|la mer|estee lauder|estée lauder|clinique|shiseido|资生堂|資生堂|sk-ii|skii|
kiehl's|kiehls|biotherm|sisley|helena rubinstein|hr赫莲娜|guerlain|娇兰|嬌蘭|
dior|chanel|gucci|prada|versace|burberry|hermes|爱马仕|愛馬仕|louis vuitton|vuitton|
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
yoshinoya|sushiro|genki|mos burger|jollibee|haidilao|海底捞|haidilao|
'''
# 香港/亚洲本地连锁（中文或特定英文名）
CN_BRAND = '''
佐丹奴|giordano|bossini|baleno|g2000|textwood|six sixtyeight|6ixty8ight|
莎莎|sa sa|卓悦|bonjour|colourmix|卡莱美|万宁|mannings|屈臣氏|watsons|
周大福|周生生|六福|谢瑞麟|tsl|英皇珠寶|emperor jewellery|三宝|三寶|
稻香|太兴|太興|翠华|翠華|大家乐|大家樂|大快活|满记|滿記|许留山|許留山|
添好运|添好運|鼎泰丰|鼎泰豐|喜茶|奈雪|蜜雪|海底捞|海底撈|太二|九毛九|
元绿|元綠|千两|千両|凯施|凱施|一鸣|一鳴|何洪记|何洪記|九记牛腩|九記牛腩|
八方云集|八方雲集|力王|百佳|parknshop|惠康|wellcome|宜家|ikea|
丰泽|豐澤|fortress|百老汇|百老匯|broadway|苏宁|suning|顺丰|sf express|
'''
def clean_pat(s):
    parts = [p.strip() for p in re.split(r'[|\n]', s) if p.strip()]
    return re.compile('|'.join(re.escape(p) if not p.startswith('\\') else p for p in parts), re.I)
BRAND_RE = clean_pat(BRANDS)
CN_RE = clean_pat(CN_BRAND)
# 豁免：本地小店名含品牌通用词（人工确认）
EXACT_KEEP = set()  # 命中后逐条人工判，先不预设

hits = []
for i, r in enumerate(rows, 1):
    nm = dec(r.get('公司名稱', '')).strip()
    reasons = []
    m = BRAND_RE.search(nm)
    if m:
        reasons.append('国际:' + m.group(0))
    m2 = CN_RE.search(nm)
    if m2:
        reasons.append('本地:' + m2.group(0))
    if reasons:
        hits.append([i, nm, r.get('類別', ''), ';'.join(reasons), r.get('數據源', '')])
with open(os.path.join(OUT, '_ultimate_hits.csv'), 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f); w.writerow(['行号','公司名','类别','命中','来源']); w.writerows(hits)
print('终极广谱命中', len(hits), '条 -> _ultimate_hits.csv')
for h in hits:
    print('%d|%s|%s|%s' % (h[0], h[1], h[2], h[3]))
