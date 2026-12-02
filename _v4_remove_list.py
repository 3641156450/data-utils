# -*- coding: utf-8 -*-
"""第四遍全量人工复核：逐条读过确认要剔的公司名关键词清单。

按公司名匹配（解码后小写子串），不用行号——前几轮补量后行号已漂移。
每项 (关键词, 原因)。执行前先看诊断输出，人工核对是否误伤。
"""
from _human2_bad_names import norm

V4_REMOVE = [
    # === 健身/瑜伽/舞蹈/武道/运动培训（服务类，非实业）===
    ('f45 training', '健身训练'), ('fit24', '健身训练'),
    ('sdm jazz', '舞蹈学院'), ('raw personal training', '私人健身'),
    ('one personal training', '私人健身'), ('goji studios', '健身连锁'),
    ('bodyexpress', '健身'), ('合氣道修道館', '武道道场'),
    ('雨天晴劍擊', '击剑中心'), ("master kim's mei foo martial arts", '武术'),
    ('yogis lab', '瑜伽'), ('power boxing', '拳击'),
    ('letsfitmicky', 'TRX健身'), ('詠春國術會', '国术会'),
    ('golfzon', '室内高尔夫'), ('夢舞台演藝訓練', '演艺培训'),
    ('base performance', '运动表现训练'), ("let's spin studio", '动感单车'),
    ('tula movement', '运动培训'), ('howan ballet', '芭蕾舞'),
    ('spinderella pole', '钢管舞'), ('leading archery', '射箭'),
    ('pickleball', '匹克球运动室'), ('聚賢舍 dojo', '道场'),
    ('16fit', '健身'), ('xo pole', '钢管舞'), ('poleup', '钢管舞'),
    ('演藝教室', '演艺培训'), ('wing chun tong', '咏春拳馆'),
    ('the vocalist studio', '歌唱培训'), ('龍騰體操中心', '体操中心'),
    ('msj taekwondo', '跆拳道'), ('武館', '武馆'),
    ('nrg taekwondo', '跆拳道'), ('樂儀社歌唱中心', '歌唱中心'),
    ('training for life', '健身训练'), ('卓林教室', '补习教室'),
    ('lalafit studio', '健身'), ('star dancing club', '舞蹈教室'),
    ('dojo studio', '道场'), ('espada bjj', '巴西柔术'),
    ('moove - the motion hub', '运动空间'), ('正道舘', '武馆'),
    ('sapere aude study room', '自习室'), ('m48 wellness lab', '健身康复'),
    # === 政府/公共设施/公园/街市/屋邨/体育馆/车站 ===
    ('青嶼幹線訪客中心', '政府访客中心'), ('荔景社區健康促進中心', '社区健康中心'),
    ('promenade wifi hotspot', '政府WiFi热点'), ('central harbourfront event space', '政府活动场地'),
    ('香港會議展覽中心宴會廳', '会展中心'), ('南昌站', '港铁站'),
    ('奧運站', '港铁站'), ('po on road market', '政府街市'),
    ('chui yu road rest garden', '休憩处'), ('li cheng uk garden', '公园'),
    ('sham shui po market', '政府街市'), ('tai po sports ground', '体育馆'),
    ('kwong fuk football ground', '足球场'), ('大埔墟站', '港铁站'),
    ('富亨邨', '屋邨'), ('宏福苑', '屋苑'), ('chui lok street garden', '休憩处'),
    ('tai po farmers', '农夫市集'), ('神農園側空地', '空地非商户'),
    ('六鄉新村', '乡村'), ('plover cove road market', '政府街市'),
    ('運頭塘邨', '屋邨'), ('大埔頭勤園', '村社团'), ('中國移動', '上市公司/大企业'),
    # === 招聘/雇佣中介 ===
    ('a.c.j international recruitment', '招聘中介'),
    ('esquel graduate recruitment', '招聘中介'), ('r.e.d recruitment', '招聘中介'),
    # === 金融/保险/拍卖/估值 ===
    ('匡時拍賣', '拍卖/金融'), ('wave chow', '保险代理MDRT'),
    ('german life global', '保险/金融'), ('滙德環球', '保险/金融'),
    # === 传媒/影院/娱乐 ===
    ('china 3d digital entertainment', '传媒娱乐'), ('themediaprohk', '传媒'),
    ('mcl cheung sha wan', '影院'), ('美國冒險樂園', '娱乐场所'),
    ('超自然劇本殺館', '剧本杀'), ('on board boardgame', '桌游屋'),
    ('q 劇本殺餐廳', '剧本杀'), ('pot black snooker', '桌球室'),
    ('luckydarts', '飞镖娱乐'),
    # === 保健/医药/宠物医疗 ===
    ('geneharbor', '保健品'), ('維特健靈', '保健品'),
    ('養身堂', '养生馆'), ('御季元養生', '养生食材'),
    ('sante young organic', '保健品'), ('寵健絡寵物復健', '宠物医疗'),
    # === 非实业机构 ===
    ('videotage', '影像艺术机构'), ('微信公眾號申請', '非香港企业服务'),
]

# 精确豁免：这些虽含上述特征词，但前几轮人工确认是实业/餐厅字号，误伤须保留
V4_KEEP = [
    '菜鮮生街市',       # 生鲜超市
    '舊街市五仔記',     # 餐厅字号
    '青苗琴行', '通利琴行',  # 卖乐器实业
    '世界潛水工程',     # 水下工程实业
    'grace pearl',      # 珠宝制造
    'dr. car servicing',  # 汽修字号
    'dr. so restaurant',  # 餐厅字号
    'inversion fitness equipment',  # 卖健身器材零售
    '博菲特健身器材',   # 卖健身器材零售
    '力健研', '日健研',  # 保健器材/健康食品零售，保留待核
    '大角嘴洗衣店',     # 洗衣店实业，只是地址里带「奧運站」站名
]

def hit_reason(name):
    n = norm(name)
    if any(norm(k) in n for k in V4_KEEP):
        return None
    for k, why in V4_REMOVE:
        if norm(k) in n:
            return why
    return None
