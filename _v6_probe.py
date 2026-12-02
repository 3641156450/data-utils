# -*- coding: utf-8 -*-
r"""第六轮候选词探针：只做命中统计，不做判定。
输出每个候选词在当前交付件的命中数 + 命中清单，供人工逐条核对。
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


# 候选词表：人工读完 10000 条后记下的漏网类，先用包含式扫，再由人工核对误伤。
GROUPS = {
    'A_简体餐饮连锁': [
        '太兴', '翠华', '味千拉面', '牛角日本烧肉', '萨莉亚', '争鲜', 'mos burger',
        '丸龟制面', '鸿星海鲜', '圣安娜', '一风堂', 'pret a manger', 'shake shack',
        '和民', '吉野家', '肯德基', '必胜客', '汉堡王', '德克士', '真功夫',
        '大家乐', '_table_top_placeholder_', '凑凑', '喜茶', '奈雪', '蜜雪冰城',
        '85度c', ' CoCo', 'coco都可', '一点点', '书亦烧仙草', '古茗', '茶百道',
        '杨国福', '张亮麻辣烫', '海底捞', '呷哺', '西贝', '外婆家', '绿茶餐厅',
        '新白鹿', '南京大牌档', '探鱼', '江边城外', '云海肴', '望湘园',
    ],
    'B_国际大牌化妆品': [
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
    'C_跨国集团上市': [
        'g2000', 'levi strauss', 'next sourcing', '建滔', 'kingboard', '太古',
        'taikoo', '创科', 'techtronic', '许留山', '理士', 'leoch',
        'david m k wong', 'nouvelle consultancy', 'alan to ai', '高迪工程顧問',
        '长江实业', '长和', '新鸿基', '新地', '恒隆', '九龙仓', '太古地产',
        '港交所', '中电控股', '中华电力', '中電', '港灯', '電能實業',
        '金沙', '银河娱乐', '新濠', '永利', '美高梅', 'dfs ', 'cdf',
    ],
    'D_顾问会计传媒': [
        'consulting', 'consultancy', '顧問', '顾问', 'accounting', '會計師',
        '会计师事务所', '會計師行', 'design studio', 'creative group',
        'production house', 'advertising', 'public relations', 'pr agency',
        'media ', '傳媒', '传媒', 'law firm', '律師行', '律师事务所',
    ],
    'E_航空银行电讯': [
        'emirates', 'airline', '航空', 'cathay', '国泰', '港龙', 'dragonair',
        'singapore airlines', 'qatar airways', 'british airway', 'air china',
        'bank', '银行', '銀行', 'hsbc', '滙豐', '恒生', 'hang seng',
        '渣打', 'chartered', '中银', '中國銀行', '花旗', 'citibank',
        'insurance', '保險', '保险', 'pccw', 'csl', 'smartone', '3 hk',
        'suning', '苏宁',
    ],
    'F_纯地名商场大厦': [
        ' shopping centre', ' shopping center', ' plaza', ' mall', ' centre',
        ' center', ' building', ' tower', '商業中心', '商場', '大厦', '大廈',
        '廣場', '广场', '酒店', 'hotel', 'inn', 'hostel', 'residence',
    ],
}


def main():
    with open(CSV, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    names = [dec(r.get('公司名稱', '')) for r in rows]
    print('当前交付件 %d 条' % len(rows))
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
        print('  小计去重命中 %d' % len(set().union(*allhit.values())) if allhit else '  小计 0')

    out = os.path.join(OUT, '_v6_probe_hits.csv')
    with open(out, 'w', encoding='utf-8-sig', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['行号', '公司名', '类别', '命中词', '来源'])
        for w in sorted(allhit):
            for i in sorted(allhit[w]):
                r = rows[i]
                wr.writerow([i + 1, names[i], r.get('類別', ''), w, r.get('數據源', '')])
    print('\n命中明细 -> %s (%d 行, 含一词多命中)' % (out, sum(len(v) for v in allhit.values())))


if __name__ == '__main__':
    main()
