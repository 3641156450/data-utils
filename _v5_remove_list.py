# -*- coding: utf-8 -*-
r"""第五轮全量人工复核判定清单（10000 条逐条读后形成）。

口径：用户「除了非常确定没有问题的，否则就算有问题」+ 第四轮升级后的
「上市公司/大型连锁一律剔」。

匹配分三路，避免误伤：
  V5_KEEP     —— 包含式豁免，命中即保留（含地名的实业店名等）
  V5_EXACT    —— 精确全名（解码后 lower 全等），用于纯地名/商场/大厦/品牌短名
  V5_CONTAINS —— 包含式，仅用于确定的品牌词与明确机构特征词
"""
import re

_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')


def norm(s):
    s = _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
    return s.lower().strip()


# ---------- 豁免：命中即保留，先于一切剔除 ----------
V5_KEEP = [
    '通利琴行', '青苗琴行', '卓韻琴行', '樂研琴行',
    'tom lee music', 'artus piano',
    '23theatre廿叄影視工程', '大角嘴洗衣店', '舊街市五仔記',
    '菜鮮生街市', '鴻星國際肉類批發', '世界潛水工程', '華成潛水器材公司',
    'inversion fitness equipment', '博菲特健身器材',
    'dr. car servicing', 'dr. so restaurant',
    'food court', '大埔財利漆油',
    '新口味 rich kitchen',
    # 诊断复核出的误伤，人工确认保留
    '養生糊',              # 甜品店名，不是养生机构
    '養心殿台式養生鍋',      # 火锅店，"養生鍋"是锅底
    'hui lau shan food manufacturing',  # 食品制造厂，实业
    'wellness living 韓式裱花',  # 韩式裱花香薰蜡烛手作，不是健康养生
    'gp party',            # 派对用品零售店，不是派对屋
    'tattooart studio',    # 纹身工作室，不是画室
    'skincare centre',     # 普通美容院，前四轮均保留
    'skincare center',
    '肌妍美',              # 普通美容院
    # 含地名但本体是实业，人工确认保留
    '元朗冰室', '香港電業公司', '香港仔潮州海鮮酒家', '香港洋酒超市',
    '深水埗電子', '大埔潤記花店', '大埔東江雞酒家', '大埔電機電池',
]


# ---------- 精确全名剔除（纯地名 / 商场 / 大厦 / 短品牌名） ----------
V5_EXACT = {
    # 纯地名 / 街道 / 村名
    '香港': '纯地名POI',
    '荃灣': '纯地名POI',
    '元朗': '纯地名POI',
    '長沙灣': '纯地名POI',
    '深水埗': '纯地名POI',
    '深水埗順寧道': '纯地名POI',
    '大埔': '纯地名POI',
    '大埔普益街': '纯地名POI',
    '大埔黃宜坳村': '村名POI',
    '保安三街': '纯地名POI',
    '瑞安街': '街道名POI',
    'gima street': '街道名POI',
    'pan chung village': '村名POI',
    '九龍駅': '地名型POI',
    '東京駅': '地名型POI',
    'kong chai': '人名/地名型',
    # 商场 / 大厦 / 会所 / 博物馆
    '中港城': '商场/大厦名',
    'dragon centre': '商场名',
    'trinity towers': '大厦名',
    'manor centre': '大厦名',
    'the ascent': '大厦名',
    '西九龍中心5樓蘋果商場': '商场地址型',
    '九龍百貨商場': '商场名',
    '友興大廈': '大厦名',
    '金必多大廈': '大厦名',
    '美楓大廈': '大厦名',
    'wing hing building': '大厦名',
    'kwong fuk commercial centre': '商业中心地址型',
    'fu shin shopping centre': '商场名',
    '新達廣場': '商场名',
    '大埔超級城': '商场名',
    '大埔昌運中心': '商场名',
    '昌運中心': '商场名',
    'minna mall': '商场名',
    'tai po plaza': '商场名',
    'tai po mega mall': '商场名',
    'tai po centre': '商场名',
    'tai po central town square': '商场名',
    'tai yuan shopping centre': '商场名',
    'fortune plaza': '商场名',
    'jade plaza': '商场名',
    'the brick museum': '博物馆非实业',
    '寶湖花園': '屋苑名',
    '寶湖花園商場': '商场名',
    'lakeview garden': '屋苑名',
    'grand palisades': '屋苑名',
    'parc versailles': '屋苑名',
    '八號花園': '屋苑名',
    'eightland gardens': '屋苑名',
    'apm': '商场名APM',
    '618上海街': '地标街区名',
    '高登電腦中心': '电脑商场POI',
    '新高登電腦廣場': '电脑商场POI',
    '黃金電腦商場': '电脑商场POI',
    '太湖花園第二期住客會所': '屋苑会所非实业',
    '鳳德商場 fung tak commercial centre': '商场名',
    '西九龍商務中心': '商务中心非实业',
    '中港城': '商场/大厦名',
    # 酒店 / 宾馆（非中小企业实业）
    '九龍珀麗酒店': '酒店型非实业',
    'starphire hotel': '酒店型非实业',
    '陽光酒店': '酒店型非实业',
    'bridal tea house hotel': '酒店型非实业',
    'metroplace olympic hotel': '酒店型非实业',
    '黃金酒店': '酒店型非实业',
    '大埔賓館': '宾馆型非实业',
    'tai po inn': '宾馆型非实业',
    'mk酒店 hotel mk': '酒店型非实业',
    '盛世酒店 epoch hotel': '酒店型非实业',
    '富薈旺角酒店 iclub mong kok hotel': '酒店型非实业',
    '香港啟德帝盛酒店 dorsett kai tak': '酒店型非实业',
    '工業家酒店 the ind hotel': '酒店型非实业',
    'iw hotel': '酒店型非实业',
    'hotel mk': '酒店型非实业',
    # 短品牌名精确
    'csl': '上市电讯连锁',
    'csl shop': '上市电讯连锁',
    'hkt': '上市电讯连锁',
    'kfc': '国际餐饮连锁',
    'lg': '国际电子连锁',
    'daiso': '国际连锁百货',
    'nike': '国际服装连锁',
    'nike store': '国际服装连锁',
    'baleno': '上市服装连锁',
    '班尼路': '上市服装连锁',
    'asus': '国际电子连锁',
    'asus store': '国际电子连锁',
    'asus rog pro shop': '国际电子连锁',
    'new era cap': '国际服装连锁',
    'fila': '国际服装连锁',
    'gu': '国际服装连锁',
    'salomon': '国际服装连锁',
    'garmin': '国际服装连锁',
    'muji': '大型连锁零售',
    '無印良品': '大型连锁零售',
    'ikea': '大型连锁零售',
    '宜家家居': '大型连锁零售',
    '一田百貨': '上市百货连锁',
    '大埔一田百貨': '上市百货连锁',
    'best mart 360° 優品 360°': '上市零售连锁',
    'owndays 新達廣場店 uptown plaza': '国际眼镜连锁',
    'jins': '国际眼镜连锁',
}

# ---------- 包含式剔除（确定品牌词 / 明确机构特征词） ----------
V5_CONTAINS = [
    # 上市珠宝 / 钟表
    ('周生生', '上市珠宝连锁'),
    ('六福', '上市珠宝连锁'),
    ('周大福', '上市珠宝连锁'),
    ('prince jewellery', '上市珠宝连锁'),
    ('portuguese jewellery', '上市珠宝连锁'),
    ('just gold', '上市珠宝连锁'),
    # 上市餐饮 / 超市 / 零售连锁
    ('太興', '上市餐饮连锁'),
    ('tai hing', '上市餐饮连锁'),
    ('cafe de coral', '上市餐饮连锁'),
    ('大家乐', '上市餐饮连锁'),
    ('大家食', '上市餐饮连锁集团'),
    ('大快活', '上市餐饮连锁'),
    ('海底捞', '上市餐饮连锁'),
    ('haidilao', '上市餐饮连锁'),
    ('元気寿司', '上市餐饮连锁'),
    ('食其家', '上市餐饮连锁'),
    ('ippudo', '上市餐饮连锁'),
    ('一蘭', '上市餐饮连锁'),
    ('pizzaexpress', '上市餐饮连锁'),
    ('pizza express', '上市餐饮连锁'),
    ('caltex', '上市石油连锁'),
    # esso 不用包含式：accessories / espresso 都含 esso 子串，会大量误伤。
    # 改为全词边界正则，在 V5_REGEX 中处理。
    ('smartone', '上市电讯连锁'),
    ('1o1o', '上市电讯连锁'),
    ('pccw', '上市电讯连锁'),
    ('中國移動', '上市电讯连锁'),
    ('new balance', '国际服装连锁'),
    ('adidas', '国际服装连锁'),
    ('uniqlo', '国际服装连锁'),
    ('mcdonald', '国际餐饮连锁'),
    ('麥當勞', '国际餐饮连锁'),
    ('mccafe', '国际餐饮连锁'),
    ('starbucks', '国际餐饮连锁'),
    ('星巴克', '国际餐饮连锁'),
    ('subway', '国际餐饮连锁'),
    ('胡椒廚房', '上市餐饮连锁'),
    ('pepper lunch', '上市餐饮连锁'),
    ('gyu-kaku', '上市餐饮连锁'),
    ('牛角 gyu-kaku', '上市餐饮连锁'),
    ('gyu shige', '上市餐饮连锁'),
    ('牛繁', '上市餐饮连锁'),
    ('溫野菜', '上市餐饮连锁'),
    ('温野菜', '上市餐饮连锁'),
    ('味千拉麵', '上市餐饮连锁'),
    ('ajisen', '上市餐饮连锁'),
    ('太平洋酒吧', '上市酒吧连锁'),
    ('bar pacific', '上市酒吧连锁'),
    ('鸿福堂', '上市饮品连锁'),
    ('鴻福堂', '上市饮品连锁'),
    ('許留山', '上市甜品连锁'),
    ('hui lau shan', '上市甜品连锁'),
    ('老虎堂', '大型茶饮连锁'),
    ('tiger sugar', '大型茶饮连锁'),
    ('gong cha', '大型茶饮连锁'),
    ('coco fresh tea', '大型茶饮连锁'),
    ('sharetea', '大型茶饮连锁'),
    ('歇腳亭', '大型茶饮连锁'),
    ('happy lemon', '大型茶饮连锁'),
    ('快樂檸檬', '大型茶饮连锁'),
    ('comebuytea', '大型茶饮连锁'),
    ('一芳台灣水果茶', '大型茶饮连锁'),
    ('三聯書店', '上市书店连锁'),
    ('chung hwa book', '上市书店连锁'),
    ('商務印書館', '上市书店连锁'),
    ('massimo', '上市书店连锁'),
    ('屈臣氏', '上市零售连锁'),
    ('watsons', '上市零售连锁'),
    ('萬寧', '上市零售连锁'),
    ('mannings', '上市零售连锁'),
    ('莎莎', '上市零售连锁'),
    ('卓悅', '上市零售连锁'),
    ('bonjour', '上市零售连锁'),
    ('百老滙', '上市电器连锁'),
    ('蘇寧', '上市电器连锁'),
    ('小米', '上市电子连锁'),
    ('xiaomi', '上市电子连锁'),
    ('華為', '上市电子连锁'),
    ('huawei', '上市电子连锁'),
    ('聯想', '上市电子连锁'),
    ('lenovo', '上市电子连锁'),
    ('英格蜜兒', '上市美容连锁'),
    ('莎娜美', '上市美容连锁'),
    ('亮視點', '上市眼镜连锁'),
    ('marathon sports', '大型体育用品连锁'),
    ('sports card hong kong store', '大型体育用品连锁'),
    ('toys r us', '大型玩具连锁'),
    ('7-eleven', '便利店型业态'),
    ('circle k', '便利店型业态'),
    # 会计师 / 顾问 / 招聘 / 商务服务
    ('certified public', '会计师行'),
    ('acctnts', '会计师行'),
    ('accountants', '会计师行'),
    ('auditor', '审计师行'),
    ('taxation', '税务顾问'),
    ('bookkeep', '簿记服务'),
    ('consultants', '顾问公司'),
    ('& associates', '事务所'),
    ('鮑氏建築師樓宇維修顧問', '建筑顾问公司'),
    ('華輝專業工程顧問', '工程顾问公司'),
    ('talentopia', '招聘/人才中介'),
    ('a.c.j international recruitment', '招聘中介'),
    ('businesspro service', '商务服务非实业'),
    ('adrive學車網', '驾驶训练机构'),
    ('ad海外學車網', '驾驶训练机构'),
    # 教育 / 音乐 / 画室 / 儿童 / 派对
    ('音樂中心', '音乐教室非实业'),
    ('music center', '音乐教室非实业'),
    ('anthelion music studio', '音乐工作室'),
    ('leisure music center', '音乐教室'),
    ('cadenza musicland', '音乐教室/琴室'),
    ('lotte music', '音乐教室/琴室'),
    ('epiphany music', '音乐教室'),
    ('hong kong chinese and western music', '音乐机构非实业'),
    ('little prince art', '画室非实业'),
    ('big hose art workshop', '艺术工作室非实业'),
    ('lax art workshop', '艺术工作室非实业'),
    ('art workshop', '艺术工作室非实业'),
    # art studio 不用包含式：tattooart studio（纹身店）会被误伤，改全词边界正则。
    ('art painting', '画室非实业'),
    ('paint in sense art studio', '画室非实业'),
    ('愛藝術工作室', '艺术工作室非实业'),
    ('隨心藝社', '艺术工作室非实业'),
    ('享藝館', '艺术工作室非实业'),
    ('joyful art', '艺术工作室非实业'),
    ('drawaholic', '画室非实业'),
    ('artswalker', '艺术工作室非实业'),
    ('diy-手作坊', '手作教室非实业'),
    ('pikabox', '派对/玩具屋非实业'),
    ('gp party', '派对用品/派对屋'),
    ('kids leaderland', '儿童乐园非实业'),
    ('童實野町', '儿童乐园非实业'),
    ('west 9 zone kids', '儿童乐园非实业'),
    ('kiddie kloud', '儿童乐园非实业'),
    ('baby.brain', '早教机构非实业'),
    ('kmearlychildhood', '早教机构非实业'),
    ('sky rink', '溜冰场非实业'),
    ('tutorial', '补习教育机构'),
    ('補習', '补习教育机构'),
    # 医疗 / 健康 / 养生 / 保健
    ('wellness centre', '健康养生中心'),
    ('wellness living', '健康养生产品'),
    ('healing', '疗愈/养生非实业'),
    ('養生', '养生保健非实业'),
    ('养生', '养生保健非实业'),
    ('保健', '保健品/保健服务'),
    ('medicentre', '医学美容中心'),
    ('medical', '医疗机构'),
    ('診所', '诊所'),
    ('诊所', '诊所'),
    ('牙醫', '牙医诊所'),
    ('牙医', '牙医诊所'),
    ('dentist', '牙医诊所'),
    ('clinic', '诊所'),
    ('pharmacy', '药房'),
    ('藥房', '药房'),
    ('药房', '药房'),
    ('hospital', '医院'),
    ('醫院', '医院'),
    ('醫學美容', '医学美容'),
    ('医学美容', '医学美容'),
    ('skincare centre', '美容中心边界'),
    ('skincare center', '美容中心边界'),
    ('肌妍美', '美容中心边界'),
    ('舒緩領域', '舒缓/疗愈边界'),
    ('足佳坊', '足浴按摩边界'),
    ('怡足坊', '足浴按摩边界'),
    # 宗教 / 社团 / 政府 / 公共设施
    ('教堂', '宗教场所'),
    ('教會', '宗教场所'),
    ('church', '宗教场所'),
    ('寺廟', '宗教场所'),
    ('佛教', '宗教场所'),
    ('協會', '协会非实业'),
    ('协会', '协会非实业'),
    ('association', '协会非实业'),
    ('政府', '政府机构'),
    ('government', '政府机构'),
    ('立法會', '政府机构'),
    ('議員辦事處', '政府机构'),
    ('訪客中心', '政府访客中心'),
    ('綠在', '环保回收设施非实业'),
    ('李鄭屋邨', '公共屋邨地名'),
    ('住客會所', '屋苑会所非实业'),
    ('videotage', '影像艺术机构'),
    ('geneharbor', '保健品'),
    ('匡時拍賣', '拍卖/金融'),
]

# 全词边界正则：避免子串误伤
V5_REGEX = [
    (re.compile(r'\besso\b'), '上市石油连锁'),
    (re.compile(r'\bart\s+studio\b'), '画室非实业'),
]


def hit_reason(name):
    """返回 (原因, 命中词) 或 None。"""
    n = norm(name)
    for k in V5_KEEP:
        if norm(k) in n:
            return None
    if n in V5_EXACT:
        return (V5_EXACT[n], '<精确>')
    for kw, why in sorted(V5_CONTAINS, key=lambda x: -len(x[0])):
        if norm(kw) in n:
            return (why, kw)
    for rx, why in V5_REGEX:
        if rx.search(n):
            return (why, rx.pattern)
    return None
