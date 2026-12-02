# -*- coding: utf-8 -*-
r"""从探针命中表生成第六轮静态精确剔除表（人工已逐条核对）。"""
import csv
import os
from collections import OrderedDict

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(BASE, '..'))
HITS = os.path.join(OUT, '_v6_probe_hits.csv')

# 高置信词：探针里该词的全部命中，人工逐条看过，全部判定剔除。
WORD_REASON = OrderedDict([
    ('太兴', '上市餐饮连锁(简体漏网)'),
    ('翠华', '上市餐饮连锁(简体漏网)'),
    ('味千拉面', '上市餐饮连锁(简体漏网)'),
    ('牛角日本烧肉', '上市餐饮连锁(简体漏网)'),
    ('萨莉亚', '上市餐饮连锁(简体漏网)'),
    ('争鲜', '大型寿司连锁(简体漏网)'),
    ('mos burger', '国际餐饮连锁(简体漏网)'),
    ('丸龟制面', '国际餐饮连锁(简体漏网)'),
    ('鸿星海鲜', '上市餐饮连锁(简体漏网)'),
    ('圣安娜', '上市饼屋连锁(简体漏网)'),
    ('一风堂', '国际餐饮连锁(简体漏网)'),
    ('pret a manger', '国际餐饮连锁(简体漏网)'),
    ('shake shack', '国际餐饮连锁(简体漏网)'),
    ('和民', '上市餐饮连锁(简体漏网)'),
    ('gucci', '国际奢侈品牌'),
    ('guerlain', '国际化妆品品牌'),
    ('helena rubinstein', '国际化妆品品牌'),
    ('hourglass', '国际化妆品品牌'),
    ('issey miyake', '国际服装品牌'),
    ('kenzo', '国际服装品牌'),
    ('kilian', '国际化妆品品牌'),
    ('kodak', '国际品牌服装授权'),
    ('loccitane', '国际化妆品品牌'),
    ("l'occitane", '国际化妆品品牌'),
    ('longchamp', '国际奢侈品牌'),
    ('longines', '国际钟表品牌'),
    ('m.a.c', '国际化妆品品牌'),
    ('maison margiela', '国际奢侈品牌'),
    ('michael kors', '国际奢侈品牌'),
    ('mioggi', '上市美容连锁'),
    ('giorgio armani', '国际奢侈品牌'),
    ('armani', '国际奢侈品牌'),
    ('jo malone', '国际化妆品品牌'),
    ('jimmy choo', '国际奢侈品牌'),
    ('tommy hilfiger', '国际服装品牌'),
    ('chopard', '国际钟表品牌'),
    ('arabica', '国际咖啡连锁'),
    ('caviar house', '国际奢侈食品连锁'),
    ('prada', '国际奢侈品牌'),
    ('chanel', '国际奢侈品牌'),
    ('tom ford', '国际化妆品品牌'),
    ('burberry', '国际奢侈品牌'),
    ('estee lauder', '国际化妆品品牌'),
    ('shiseido', '国际化妆品品牌'),
    ('laneige', '国际化妆品品牌'),
    ('innisfree', '国际化妆品品牌'),
    ('lancome', '国际化妆品品牌'),
    ('biotherm', '国际化妆品品牌'),
    ('bobbi brown', '国际化妆品品牌'),
    ('sisley', '国际化妆品品牌'),
    ('g2000', '上市服装集团'),
    ('levi strauss', '跨国服装集团'),
    ('next sourcing', '跨国上市服装集团'),
    ('kingboard', '上市集团(建滔)'),
    ('techtronic', '上市集团(创科)'),
    ('leoch', '上市集团(理士)'),
    ('suning', '上市电器连锁(简体漏网)'),
    ('emirates', '国际航空公司'),
    ('consulting', '顾问公司非实业'),
    ('consultancy', '顾问公司非实业'),
    ('顧問', '顾问公司非实业'),
    ('design studio', '设计工作室非实业'),
    ('creative group', '创意公司非实业'),
    ('advertising', '广告公司非实业'),
    ('高迪工程顧問', '工程顾问公司'),
    ('alan to ai', '顾问公司非实业'),
    ('david m k wong', '会计师事务所'),
    ('nouvelle consultancy', '顾问公司非实业'),
])

# 命中词里有误伤，只按精确全名剔（人工逐条看过）。
EXACT_FIX = OrderedDict([
    ('coco壹番屋(康怡广场店)', '国际餐饮连锁(简体漏网)'),
    ('coco壹番屋 (朗豪坊)', '国际餐饮连锁(简体漏网)'),
    ('taikoo sugar ltd', '上市集团(太古)'),
    ('taikoo asian motors ltd', '上市集团(太古)'),
    ('fresh', '国际化妆品品牌'),
    ('csl shop csl專門店', '上市电讯连锁'),
    ('icome tosee multimedia studio', '多媒体工作室非实业'),
])


def main():
    with open(HITS, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    picked = OrderedDict()
    for r in rows:
        why = WORD_REASON.get(r['命中词'])
        if why:
            picked[r['公司名'].strip().lower()] = why
    for n, why in EXACT_FIX.items():
        picked[n.lower()] = why
    print('生成精确剔除 %d 条' % len(picked))
    target = os.path.join(BASE, '_v6_exact_generated.py')
    with open(target, 'w', encoding='utf-8') as f:
        f.write('# -*- coding: utf-8 -*-\n')
        f.write('"""由 _v6_make_exact.py 从探针命中表生成，人工已逐条核对。"""\n')
        f.write('V6_EXACT = {\n')
        for n, why in sorted(picked.items()):
            f.write('    %r: %r,\n' % (n, why))
        f.write('}\n')
    print('->', target)


if __name__ == '__main__':
    main()
