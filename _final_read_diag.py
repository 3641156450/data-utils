# -*- coding: utf-8 -*-
r"""最后一次全量人工复核的品牌/连锁漏网诊断。

只诊断、不写盘。把 1-10000 条人工读出的所有疑似连锁、国际大牌、跨国集团、
含糊专业服务全部做成关键词表，扫当前交付件，输出实际命中全名，供人工核对误伤。

用法：
    python -X utf8 _final_read_diag.py
输出：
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
    s = re.sub(r'(limited|ltd|company|co|inc|corporation|corp|hongkong|hk)', '', s)
    return s


# ---- 中文连锁/简写（包含式；中文短词只用于连锁品牌，不用纯地名） ----
CN_CONTAINS = [
    '摩斯汉堡', '摩斯漢堡', 'mosburger', '鼎泰丰', '鼎泰豐', '喜茶', 'heytea',
    '翡翠拉面', '翡翠拉麵', '千両', 'ruby tuesday', '优之良品', '優之良品',
    '敏华冰厅', '敏華冰廳', '面包新语', '麵包新語', 'breadtalk', '赛百味', '賽百味',
    'subway', 'pret', '茶汤会', '茶湯會', 'hotel chocolat', 'm&s café', 'marks&spencer',
    '许留山', '許留山', '圣安娜', '聖安娜', 'saint honore', 'sainthonore',
    '太兴', '太興', '味千', '牛角', '翠华', '翠華', '萨莉亚', '薩莉亞', '争鲜', '爭鮮',
    '一风堂', '一風堂', '丸龟制面', '丸龜製麵', '鸿星海鲜', '鴻星海鮮', 'shake shack',
    '星巴克', 'starbucks', '麦当劳', '麥當勞', 'mcdonald', '肯德基', 'kfc', '必胜客',
    'pizzahut', '吉野家', '大家乐', '大家樂', '大快活', '满记', '滿記', '满记甜品',
    '哈根达斯', 'häagen-dazs', 'haagen-dazs', 'godiva', '歌帝梵',
    # 跨国集团/品牌中文
    '百加得', 'bacardi', '博世', 'bosch', '伟易达', 'vtech', 'samsung', '三星',
    'polo ralph', 'ralph lauren', 'benetton', '贝纳通',
]

# ---- 英文品牌（精确全名 / 词边界正则；短词单独列防止误伤） ----
EN_EXACT = [
    'audemarspiguet', 'chloé', 'chloe', 'coach', 'dolcegabbana', 'esteelauder',
    'levis', 'levistrauss', 'swarovski', 'tissot', 'vacheronconstantin', 'moschino',
    'thombrowne', 'zegna', 'loropiana', 'swatch', 'omega', 'jaegerlecoultre',
    'panerai', 'richardmille', 'ferragamo', 'manoloblahnik', 'montblanc',
    'alexandermcqueen', 'loreal', 'ysl', 'laprairie', 'vans', 'crocs', 'puma',
    'asics', 'oofs', 'belif', 'jaguar', 'simmons', '席夢思', 'bigc', 'graco',
    'rohlig', 'atalengineering', 'atals', 'cpcaji', 'amylum', 'affco', 'kolon',
    'g2000', 'nextsourcing', 'kingboard', 'techtronic', 'leoch', 'taikoo',
    'csl', 'suning', 'emirates', 'hugoboss', 'boss', 'fresh', 'jo malone',
    'jomalone', 'bobbibrown', 'shiseido', 'lancome', 'biotherm', 'sisley',
    'laneige', 'innisfree', 'kenzo', 'isseymiyake', 'hourglass', 'kilian',
    'maisonmargiela', 'clinique', 'sephora', '丝芙兰',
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

# 只精确剔的短词（包含式会误伤 fresh fruit / csl / coco 之类，这里只在全名相等时用）
SHORT_EXACT = {
    'boss', 'omega', 'vans', 'crocs', 'puma', 'asics', 'oofs', 'belif',
    'bigc', 'fresh', 'csl', 'coco', 'media', 'pret', 'jaguar', 'samsung',
    'swatch', 'coach', 'chloe', 'chloé', 'zegna', 'montblanc', 'moschino',
    'tissot', 'panerai', 'ferragamo', 'ysl', 'loreal', 'swarovski',
}

# 广谱兜底扫描(_broad_brand_scan)确认的真漏网：精确全名，避免短词误伤。
# 2026-12-02 最后一次复核第二轮：中文别名 + 跨国集团 + 国际大牌别名。
# (特征词, 该公司名 norm 精确值) —— 特征词用原始小写名判断，norm 值做二次确认，
# 双保险避免 coach->ach 这类 norm 后缀剥离造成的误伤。
BROAD_PAIRS = [
    ('添好运', '添好运点心专门店深水埗店'),
    ('toshiba', 'toshiba'),
    ('hitachi', 'hitachieastasia'),
    ('panasonic', 'panasonic'),
    ('coach 蔻馳', 'ach蔻馳'),
    ('coach', 'ach'),
    ('skechers', 'skechers'),
    ('dyson', 'dyson'),
    ('givenchy', 'givenchy'),
    ('太二', 'taier太二老壇子酸菜魚'),
    ('康寶萊', 'fitachmonique康寶萊獨立會員'),
]

# 第三轮独立盲审(A/B两套尺子)发现的真漏网：全部来自 Overture/商场目录后补量，
# 主尺子此前完全没有这些词（omega只匹配全名、breitling/kiehl/lamer 根本不在词表）。
# 用「原始小写名特征词」匹配，不依赖 norm（COS->s、Jaeger-LeCoultre->jaegerleultre 会被 norm 破坏）。
# 每条必须是明确大牌/上市连锁，短特征词配了完整特征避免误伤。
PASS3_FEAT = [
    'omega watches', 'jaeger-lecoultre', 'breitling boutique', 'la mer',
    "kiehl's", 'ysl beauté', 'redvalentino', '稻香超級漁港', '稻香',
    'sulwhasoo', '雪花秀', '現代美容中心', '現代汽車服務中心',
]
PASS3_EXACT_NAMES = {
    'mcm', 'mlb', 'gap', 'cos', 'ghd', 'dhc', 'lee', 'tsl', 'dsv', 'oto', 'ok',
}


# 第二遍无监督分组人工读出的 129 个大牌/连锁，精确名固化防回流。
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
# 第七轮分店变体品牌（精确名，避免特征词误伤）
PASS7_EXACT = {
    '千两(太古城中心店)','千两 (美丽华广场)','八方云集锅贴水饺专门店 (天慈)',
    'Bafang Dumpling 八方雲集','Balmain Paris','Columbia','Blancpain','Bose',
    'Geox Outlet','班尼路 Baleno','Fortress Kitchen','Fortress','Fortress 豐澤','Broadway',
}
PASS2_BRAND_SET |= PASS7_EXACT


def hit(name):
    n = dec(name).lower()
    nn = norm(name)
    # 第二遍无监督分组读出的品牌（精确全名，用解码后原名匹配）
    if dec(name).strip() in PASS2_BRAND_SET:
        return '第二遍品牌:' + dec(name).strip()
    # 第三轮独立盲审固化的大牌/连锁（先判，避免被 norm 后缀剥离绕过）
    for feat in PASS3_FEAT:
        if feat in n:
            return '独立盲审品牌:' + feat
    if nn in PASS3_EXACT_NAMES:
        return '独立盲审品牌:' + nn
    if n.strip() in PASS3_EXACT_NAMES:  # COS->norm 's' 被剥坏，用原始名兜底
        return '独立盲审品牌:' + n.strip()
    for w in CN_CONTAINS:
        if w in n or re.sub(r'\s+', '', w) in re.sub(r'\s+', '', n):
            return '中文链:' + w
    m = EN_REGEX.search(n)
    if m:
        return '英文正则:' + m.group(0)
    for w in EN_EXACT:
        if w == nn or (len(w) >= 6 and w in nn):
            return '英文精确:' + w
    if nn in SHORT_EXACT:
        return '短词全名:' + nn
    for feat, exact_nn in BROAD_PAIRS:
        if feat in n and nn == exact_nn:
            return '广谱兜底:' + feat
    return None


def main():
    with open(SRC, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    hits = []
    for i, r in enumerate(rows, 1):
        nm = r.get('公司名稱', '')
        why = hit(nm)
        if why:
            hits.append([i, dec(nm), r.get('類別', ''), why, r.get('來源鏈接', '')])
    with open(DST, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['行号', '公司名', '类别', '命中原因', '来源链接'])
        w.writerows(hits)
    print('扫描 %d 条，命中 %d 条' % (len(rows), len(hits)))
    print('明细 ->', DST)
    for h in hits:
        print('%d|%s|%s|%s' % (h[0], h[1], h[2], h[3]))


if __name__ == '__main__':
    main()
