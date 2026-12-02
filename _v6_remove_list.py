# -*- coding: utf-8 -*-
r"""第六轮全量人工复核判定表（10000 条逐条读后形成）。

第六轮核心根因：前五轮连锁/上市剔除表几乎只写繁体和部分英文写法，
留下大量简体连锁名、国际大牌、跨国集团和顾问机构。

四路判定：
  V6_KEEP     —— 精确豁免，先于一切剔除
  V6_EXACT    —— 静态精确全名表（130 条，人工逐条核对，零误伤）
  V6_CONTAINS —— 高置信品牌/机构词，包含式，用于防补量回流别名
  V6_REGEX    —— 预留词边界正则
"""
import re

from _v6_exact_generated import V6_EXACT

_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')


def norm(s):
    s = _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
    return s.lower().strip()


# ---------- 豁免：命中即保留，先于一切剔除 ----------
V6_KEEP = [
    # "真功夫"在这条里是鸡腿卷的形容，不是真功夫连锁餐厅
    '有一腿真功夫雞腿捲',
    # 下面这些含 coco/coconut 子串，但不是 CoCo 壹番屋
    'coco espresso', 'coco soup', 'coconut-soup', 'cocopig', 'coco-tex',
    'rococo', 'cocoonmoon', 'incoco', 'king of coconut', '青椰 green coconut',
    # 太古城/太古坊是商场地名，本体是独立餐厅，不是太古集团
    'pici pasta bar taikoo place', 'blue bottle (taikoo)',
    # csl 出现在 wcsl 里，不是 CSL 电讯
    'worldwide computer services limited - wcsl hong kong cyberport',
    'wcsl 旗艦店 - 環球電腦服務',
    # media 出现在科技/电子公司名里，不是传媒机构
    'mediastar technology limited', 'mediabox',
    # 新地电脑是本地电脑店，新永利大排档是本地餐厅
    'sunday pc 新地電腦', '新永利大排檔',
    # 前五轮已放行的普通美容院/汽车护理，第六轮规则不碰
    'skincare centre', 'skincare center',
]


# ---------- 高置信包含式：命中的全部人工确认该剔 ----------
# 简体连锁（前五轮只有繁体写法，全部漏网）
V6_CONTAINS = [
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
    ('coco壹番屋', '国际餐饮连锁(简体漏网)'),
    # 国际大牌 / 奢侈品牌 / 化妆品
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
    # 跨国集团 / 上市电讯 / 航空
    ('g2000', '上市服装集团'),
    ('levi strauss', '跨国服装集团'),
    ('next sourcing', '跨国上市服装集团'),
    ('kingboard', '上市集团(建滔)'),
    ('techtronic', '上市集团(创科)'),
    ('leoch', '上市集团(理士)'),
    ('suning', '上市电器连锁(简体漏网)'),
    ('emirates', '国际航空公司'),
    ('taikoo sugar', '上市集团(太古)'),
    ('taikoo asian motors', '上市集团(太古)'),
    ('csl shop', '上市电讯连锁'),
    # 顾问 / 会计 / 广告 / 多媒体（第五轮只写了 consultants 复数，这批是单数/另一种写法）
    ('consulting', '顾问公司非实业'),
    ('consultancy', '顾问公司非实业'),
    ('顧問', '顾问公司非实业'),
    ('design studio', '设计工作室非实业'),
    ('creative group', '创意公司非实业'),
    ('advertising', '广告公司非实业'),
    ('david m k wong', '会计师事务所'),
    ('nouvelle consultancy', '顾问公司非实业'),
    ('alan to ai', '顾问公司非实业'),
    ('icome tosee multimedia', '多媒体工作室非实业'),
    # 补量二次挖潜时人工读出的国际大牌/上市集团，不加进交付件
    ('compaq', '国际电子品牌'),
    ('legend computer', '国际电子品牌(联想)'),
    ('breguet', '国际奢侈钟表品牌'),
    ('hutchison telecom', '上市电讯集团'),
    ('hutchison communications', '上市电讯集团'),
    # 国际品牌 Fresh 只能按精确全名剔（fresh 子串大量误伤 fresh fruit / fresh meat）
]

V6_REGEX = []


def hit_reason(name):
    """返回 (原因, 命中词) 或 None。"""
    n = norm(name)
    for k in V6_KEEP:
        if norm(k) in n:
            return None
    if n in V6_EXACT:
        return (V6_EXACT[n], '<精确>')
    for kw, why in sorted(V6_CONTAINS, key=lambda x: -len(x[0])):
        if norm(kw) in n:
            return (why, kw)
    for rx, why in V6_REGEX:
        if rx.search(n):
            return (why, rx.pattern)
    return None
