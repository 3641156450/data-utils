# -*- coding: utf-8 -*-
"""敏感口径过滤器(用户 2026-12-02 拍板: 只有非常确定没问题的才留).

判定: 类别必须在实业白名单 + 名字不得命中真禁行业特征词.
复用方: 剔除脚本 / 补量脚本 / 终检 —— 三处 import 同一份, 保证同尺子.

用法:
    from sensitive_filter import sensitive_hit
    why = sensitive_hit(name, cat)   # None=非常确定没问题 / 否则=有问题原因
"""
import re

# 实业大类白名单(类别字段): 全部是上司允许的中小企业实业
SAFE_CAT = {'餐饮食品','商贸服务','贸易','制造','服装纺织','美容美发',
            '电子机电','制造维修','建筑工程','物流运输','珠宝首饰',
            '设计服务','印刷包装','专业服务'}

# 真·禁行业特征词: 命中即敏感判有问题(排除餐饮字号/化妆品零售/中小公司名/商场地点)
SENS = {
 '宗教實體': r'教會|教会|教堂|寺廟|寺庙|道觀|道观|佛教|道教|基督教|天主教|神廟|神庙|修道院|'
            r'\bchurch\b|\btemple\b|\bchapel\b|\bgospel\b|\bministry\b|\bparish\b|'
            r'佛堂|齋堂|斋堂|禪院|禅院|精舍|佈道|布道|團契|团契|神學院|神学院|'
            r'福音|浸信會|浸信会|宣道會|宣道会|路德會|路德会|基督教|'
            r'齋|斋(?!.*(麵|面|館|馆))',
 '社團慈善': r'協會|协会|商會|商会|工會|工会|總會|总会|聯會|联会|基金會|基金会|'
            r'慈善|charity|foundation|association|\bngo\b|扶輪|扶轮|獅子會|狮子会|'
            r'同鄉會|同乡会|校友會|校友会|福利會|福利会|'
            r'\bsociety\b(?!.*(beauty|food|trading|ltd|motor|garage))',
 '政府法律': r'政府|立法會|立法会|議員|议员|法院|法庭|律師|律师|大律師|大律师|'
            r'入境處|入境事务|稅局|税局|管理局|管理處|管理处|委員會|委员会|'
            r'immigration|government|(?<!food\s)(?<!food)court\b|law\s*court|legislative|'
            r'attorney|solicitor|barrister|law\s*firm|\blegal\b',
 '醫療機構': r'醫院|医院|診所|诊所|医疗|醫療|中醫|中医|西醫|西医|牙醫|牙医|'
            r'藥房|药房|藥行|药行|hospital|clinic|medical|physician|dentist|'
            r'traditional\s+chinese\s+medicine|脱疣|脫疣|脫癦|脱癦|'
            r'母嬰健康|母婴健康|health\s*centre|medical\s*centre|medi\s*centre',
 '金融證券': r'銀行|银行|保險|保险|證券|证券|投資|投资|理財|理财|资产管理|資產管理|'
            r'\bbank\b|\binsurance\b|\bsecurities\b|asset\s*management|'
            r'wealth\s*management|financial\s*services|_stock\s*broking',
 '教育學校': r'學校|学校|学院|大學|大学|教育|培訓|培训|補習|补习|幼稚園|幼儿园|'
            r'\bschool\b|\bcollege\b|\bacademy\b|\buniversity\b|institute\s*of|'
            r'\btutor\b|tutorial|training\s+institute|reading\s+centre|閱讀中心|阅读中心',
 '上市控股': r'\bholdings?\s+(?:limited|ltd|co)\b.*\b(?:group|international)\b|'
            r'hung\s+fook\s+tong|texwinca|highway\s+holdings|'
            r'控股有限公司|\blisted\s+company\b',
 '地產物業': r'地產|地产|物業|物业|置業|置业|real\s*estate|property\s+agency|樓宇買賣',
 '殯葬': r'殯|殡|墓園|墓园|funeral|cemetery|crematorium',
 '傳媒': r'報社|报社|電視台|电视台|出版社|傳媒|传媒|news\s*agency|newspaper|'
         r'\bmedia\b(?!\s*(tech|solutions|creative))',
 '交通公共': r'巴士公司|巴士有限|\bferry\b|渡輪|渡轮|航空公司|鐵路|铁路|港鐵|港铁|'
            r'停車場|停车场|parking\s*(lot|garage)|\btransit\s*(authority|system)',
 '營業確非實業': r'sex\s*culture|性文化|成人娱乐|賭|赌\s*場|casino',
}
SENS_RE = {k: re.compile(v, re.I) for k, v in SENS.items()}

# 名字一眼是实业/普通商号的信号, 用于抵消敏感词误伤
RETAIL_SAFE = re.compile(
    r'beauty|salon|spa|cosmetic|skincare|化妝|化妆|護膚|护肤|'
    r'bakery|cake|bread|dessert|restaurant|cafe|coffee|kitchen|dining|food\s*court|foodcourt|food|'
    r'烘焙|麵包|面包|蛋糕|甜品|餐廳|餐厅|酒樓|酒楼|茶餐廳|茶餐厅|'
    r'\bholdings?\b|\bgroup\b|centre|center|'
    r'健康|養生|养生|素食|蔬菜|水果|茶|奶|湯|汤', re.I)

# 已知评审雷的公司名(21条真雷+边界, 精确小写名): 即使词表没命中也保底拦,
# 防止补量/终检时同类名换行号混回来
KNOWN_BAD_NAMES = {
    '宁波旅港同乡会','万佛寺斋堂','society for the prevention of cruelty to animals (hong kong) trustees incorporated',
    'ccb premier banking center','grace yu （yu hsin tzu 游心慈） - traditional chinese medicine in hong kong - women\'s health',
    'the legislative council complex','y.e.s. training institute',
    'shiny eyes美瞳坊－脫疣 脫癦 脫痣 專門店 手工飄眉 韓式隱形眼線 粉霧眉 絲霧眉 水晶唇 日式植睫毛 駐顏粉底 面部',
    'west kowloon law courts building','西九龍母嬰健康院','王少清母嬰健康院',
    'hung fook tong holdings ltd','texwinca holdings','gea institute singapore - overseas research campus hong kong',
    'hong kong sex culture society limited','st. stephen\'s society','莒光文化服務基金',
    'satmed health','清風堂 - 創新角度，重啟健康藍圖','采欣健康鞋墊 白髮剋星護染霜',
    'highway holdings limited',
}
_KNOWN_LOW = {n.strip().lower() for n in KNOWN_BAD_NAMES}


# 真医疗/宗教/政府特征: 即使类别是实业+有零售信号也不豁免(这些不是字号是硬雷)
NO_EXEMPT = re.compile(
    r'脱疣|脫疣|脫癦|脱癦|traditional\s+chinese\s+medicine|中醫|中医|'
    r'母嬰健康|母婴健康|medical\s+centre|medi\s*centre|'
    r'立法|法院|法庭|政府|immigration|government|legislative|court\b|'
    r'教會|教会|教堂|寺廟|寺庙|道觀|道观|齋堂|斋堂', re.I)


def sensitive_hit(name, cat):
    """返回 None=非常确定没问题; 否则返回有问题原因字符串."""
    name = (name or '').strip()
    cat = (cat or '').strip()
    low = name.lower()
    # 已知雷: 精确名 or 前缀(清单里长名被截断收录的, 用前 30 字匹配)
    if low in _KNOWN_LOW or any(low.startswith(k[:30]) for k in _KNOWN_LOW if len(k) >= 30):
        return '已知评审雷'
    hits = [k for k, rex in SENS_RE.items() if rex.search(name)]
    if hits:
        # 类别是实业 + 名字有零售/餐饮信号 -> 视为误伤放行,
        # 但真医疗/宗教/政府特征不吃豁免(美容店挂脱疣=医疗, 不是字号)
        if cat in SAFE_CAT and RETAIL_SAFE.search(name) and not NO_EXEMPT.search(name):
            return None
        return '+'.join(hits)
    if cat not in SAFE_CAT:
        return f'类别拿不准[{cat}]'
    return None
