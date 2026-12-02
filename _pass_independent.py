# -*- coding: utf-8 -*-
r"""两遍独立全绿验证的「独立盲审尺子」。

设计原则：不 import _final_read_diag / _final_read_keep / _v5 / _v6 的任何词表或豁免表，
全部词表凭独立判断重新列，A / B 两套角度不同、彼此不复用，用于两次独立验证。
每遍都从当前交付件扫描，命中供人工逐条核对（命中 ≠ 一定剔，需人工甄别误伤）。

用法：
    python -X utf8 _pass_independent.py A
    python -X utf8 _pass_independent.py B
输出：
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
    s = re.sub(r'(limited|ltd|company|co|inc|corporation|corp|hongkong|hk)', '', s)
    return s

# ============ A 套：香港本地常见连锁餐饮 + 国际消费品大牌（包含式，中文用全称） ============
SET_A_CN = [
    '星巴克','麦当劳','麦當勞','肯德基','必胜客','吉野家','大家乐','大家樂','大快活',
    '太兴','太興','翠华','翠華','满记','滿記','许留山','許留山','喜茶','奈雪',
    '海底捞','海底撈','鼎泰丰','鼎泰豐','添好运','添好運','面包新语','麵包新語',
    '赛百味','賽百味','摩斯汉堡','摩斯漢堡','萨莉亚','薩莉亞','争鲜','爭鮮',
    '味千','一风堂','一風堂','丸龟制面','丸龜製麵','鸿星海鲜','鴻星海鮮','翡翠拉面',
    '哈根达斯','歌帝梵','元祖','佳德','稻香','稻香集团','美心',' maximise','美心西饼',
    '圣安娜','聖安娜','优之良品','優之良品','零食物语','零食物語',
    '路易威登','爱马仕','香奈儿','古驰','普拉达','迪奥','范思哲','巴黎世家','圣罗兰',
    '卡地亚','劳力士','欧米茄','浪琴','帝舵','百达翡丽','江诗丹顿','积家','宝玑',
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

# ============ B 套：日韩台/国际连锁 + 奢侈珠宝美妆运动 + 跨国集团 + 专业服务（不同角度） ============
SET_B_CN = [
    '优衣库','优衣庫','无印良品','無印良品','永旺','高斯达','萨莉亚','萨莉亞',
    '一兰','一蘭','一风堂','一風堂','牛角','吉野家','寿司郎','スシロー','爭鮮','争鲜',
    '三星','现代','現代','LG','乐金','索尼','松下','东芝','東芝','日立','西门子','西門子',
    '飞利浦','飛利浦','博世','伟易达','偉易達','戴森','苹果','苹果电脑',
    '耐克','阿迪达斯','新百伦','斯凯奇','匡威','彪马','彪馬','亚瑟士','亚瑟仕',
    '华伦天奴','范思哲','纪梵希','宝格丽','寶格麗','蒂芙尼','梵克雅宝','梵克雅寶',
    '科颜氏','契尔氏','兰蔻','雅诗兰黛','倩碧','资生堂','資生堂','雪花秀','悦诗风吟',
    '肯悦','肯德基','德克士','汉堡王','汉堡','摩斯','丹尼斯','永和大王',
    '顺丰','順丰','联邦快递','敦豪','DHL','UPS','亚马逊','亞馬遜','沃尔玛','沃爾瑪',
    '麦肯锡','贝恩','波士顿咨询','普华永道','德勤','安永','毕马威','四大',
    '中原地产','中原地產','美联物业','美聯物業','利嘉阁','世纪21','世紀21',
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
        raise SystemExit('用法: python _pass_independent.py A|B')
    cn_re = [re.compile(re.escape(w).replace(r'\ ', r'\s*'), re.I) for w in cn]
    en_re = [re.compile(w, re.I) for w in en]
    return cn_re, en_re

def structure_flags(nm, cat):
    """独立的结构性疑点（不依赖任何历史词表）"""
    flags = []
    n = dec(nm).strip()
    nn = norm(nm)
    if re.search(r'https?://|www\.|\.com|\.hk\b', n, re.I):
        flags.append('名嵌网址')
    if re.search(r'\\u[0-9a-fA-F]{4}', nm):
        flags.append('unicode转义名')
    if len(re.sub(r'\s+', '', n)) <= 1:
        flags.append('单字名')
    if re.fullmatch(r'[0-9a-zA-Z]{1,3}', n.strip()):
        flags.append('极短英数名')
    return flags

def main():
    which = sys.argv[1].upper() if len(sys.argv) > 1 else 'A'
    cn_re, en_re = build(which)
    rows = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
    hits = []
    for i, r in enumerate(rows, 1):
        nm = r.get('公司名稱', '')
        n = dec(nm)
        reasons = []
        for rex in cn_re:
            if rex.search(n):
                reasons.append('中文:' + rex.pattern.replace('\\s*', ' '))
                break
        for rex in en_re:
            if rex.search(n):
                reasons.append('英文:' + rex.pattern)
                break
        for f in structure_flags(nm, r.get('類別', '')):
            reasons.append('结构:' + f)
        if reasons:
            hits.append([i, n, r.get('類別', ''), ';'.join(reasons), r.get('來源鏈接', '')])
    dst = os.path.join(OUT, '_pass%s_hits.csv' % which)
    with open(dst, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['行号','公司名','类别','命中原因','来源链接'])
        w.writerows(hits)
    print('[PASS %s] 扫 %d 条，命中 %d 条 -> %s' % (which, len(rows), len(hits), dst))
    for h in hits:
        print('%d|%s|%s|%s' % (h[0], h[1], h[2], h[3]))

if __name__ == '__main__':
    main()
