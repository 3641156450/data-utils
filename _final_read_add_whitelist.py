# -*- coding: utf-8 -*-
r"""最后一次复核补入白名单：人工逐条读过的 86 条明确实业。

来源：apply_final_read dry-run 的 86 条补入清单，人工逐条核对后：
  - 剔掉 11 条拿不准/连锁/含糊（tim ho wan 添好运连锁、银河工程集团控股、
    ecico group 控股、场地出租、传播顾问、pizza king、货代、拍照亭、
    花艺设计、纯网购、楓樹圍地名）
  - 从候选池补入 11 条明确实业（冻肉/皮艺/玻璃/钟表厂/照明/缝纫机/五金/电器/汽车音响/布业/不锈钢）
只保留「非常确定没问题」的实业，按公司名 norm 匹配候选池。
"""

ADD_NAMES = [
    # === 原 86 条里人工确认的 75 条明确实业 ===
    'country dragon limited', 'k3 accessories', '貴興基業有限公司',
    'pacific blossom limited', 'chumemall', '福昌快餐', 'savon workshop',
    '668 car audio', 'cafe sausalito', 'oyster station', '名豪海鮮火鍋專門店',
    '華記小廚', 'pack4go', '創意服裝配件公司', '大馬本土兒榴槤 - 港澳站',
    'la esperiencia', '天祥飯店', '蘭苑饎館', '檸檬冰室', '根記大排檔',
    '薄餅博士', '太子餐廳', 'taste & twist', '樂怡印刷燙金', 'rainbow print',
    'anjo food lab', 'the hinge studio', '水果兄弟', 'oh my fruits',
    'cls - we do pyro & special effect right', '中建電業', '姐妹麻辣美食小天地',
    '尚綠', 'efs service 利絡行', 'the miracle shop', 'wintech construction',
    '力麒五金', 'yau yuen enterprises', '一梵家居全屋定制', '大角咀榮發凍肉',
    '新錦園大排檔', 'oyster one', '駿威裝飾工程', 'udon dokoro imasuke',
    'ashyuk.studio', 'force welding supply co.', 'wellent computer',
    'anavil company limited', '名苑', 'my little korner', 'momiji chaya',
    'fine foods pasta', 'than thai', '良順興', '全家風味', '川品雲南米線',
    '喜歡裡米線', '明華水電五金工程', '泰嘉雯去骨海南雞飯', '廣益茶餐廳',
    '堅火鍋', 'deep燒', '石一燒 stoneone bar & restaurant', '詩嘉小廚',
    '農家滋味館', 'the menu', 'so good so yummy', '波仔記點心皇', '榮華電機',
    'ironmanstation 五金達人', 'cafe 100% 百份百餐廳', 'im aroi hong kong',
    'top thai thai food', '麥記酸辣米線', '日啡',
    # === 从候选池新挑的 11 条明确实业 ===
    '明輝海產凍肉有限公司', '裕豐皮藝材料公司 Yue Fung Craft Supply Company',
    '生利強化玻璃', 'twemco industries', 'digi s lighting 永亮照明',
    'japan jianma sewing machine', '國豐五金 kwok fung metal wares',
    'winner radio & electric co.', '銘基汽車音響', '盛昌布業有限公司',
    '恆光不銹鋼材 hang kwong metal company',
]
