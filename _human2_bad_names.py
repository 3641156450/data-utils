# -*- coding: utf-8 -*-
"""第二遍人工复核：人工判定有问题的公司名（逐条读过确认）。

行号不可靠（补量后行号漂移），改用名字匹配。
注意 HK 商场店铺目录段公司名是 \\uXXXX 转义，匹配前必须先解码。
"""
import re

_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')


def norm(s):
    """把公司名里的 \\uXXXX 解码后toLowerCase，供关键词匹配。"""
    s = _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
    return s.lower()


# (匹配子串, 判定原因)  —— 子串命中即剔
BAD = [
    # 金融银行/支付
    ('中信銀行', '银行/金融'), ('東亞銀行', '银行/金融'), ('永明金融', '金融保险'),
    ('MoneyGram', '汇款/金融'), ('Jojocash', '金融借贷'), ('Crypto Panda', '加密货币'),
    ('TMPayment', '支付/金融'), ('X Pay Hong Kong', '支付/金融'),
    ('Morgan Stanley', '投行/金融'),
    # 地产楼宇
    ('香港置業', '地产'), ('美聯物業', '地产'), ('美联物业', '地产'),
    ('Professional Properties', '地产'), ('72 Real Estate', '地产'),
    ('麗新大灣區樓盤', '地产'), ('億京發展', '地产'), ('Lai Sun Development', '地产'),
    ('我要做業主', '地产'), ('一手 二手樓盤', '地产'), ('大埔搵屋站', '地产'),
    ('大埔南坤地産', '地产'), ('Asia Food & Properties', '地产/物业'),
    ('中原地產', '地产'), ('利嘉閣', '地产'), ('一號銀海', '住宅楼盘'),
    # 医疗医药/诊所/药房/保健
    ('Smith & Nephew', '医疗器械'), ('Korea Red Ginseng', '保健品'),
    ('余仁生', '中药/保健'), ('Eu Yan Sang', '中药/保健'), ('Wai Yuen Tong', '中药/保健'),
    ('位元堂', '中药/保健'), ('東城藥房', '药房'), ('康河中醫診所', '中医诊所'),
    ('北京同仁堂', '中药'), ('Hoi Tin Tong', '龟苓膏/保健'), ('高麗蔘', '保健品'),
    ('福林燕窩參茸行', '参茸保健'), ('蔘茸', '参茸保健'), ('ProDerma', '医学美容'),
    ('ApexHealth', '健康医疗'), ('Pedorthic', '足部医疗'), ('新足保健', '保健'),
    ('Faroma Beauty', '精油芳疗'), ('Uno Beauty and Health', '健康'),
    ('溏蓮天然草本', '中草药'), ('Chiu May Li Moira Doctors', '医生诊所'),
    ('Dr. To Wai Hung', '医生'), ('同得心蟲草', '虫草食疗'), ('尚逸足養生館', '养生保健'),
    (' Sante Young Organic Barley', '保健'), ('御品堂 海參花膠', '滋补保健'),
    ('Deli-Care', '医护'), ('健營醫護', '医护'), ('大順養生館', '养生保健'),
    ('火腿佬蔘茸', '参茸保健'), ('Jebsen Medicine', '医药'), ('Q-Med International', '医药'),
    ('May Li Herb', '中草药'), ('Humanasa', '内窥镜医疗'), ('Endoscopy', '内窥镜医疗'),
    ('Sino Biopharmaceutical', '制药'), ('Boehringer Ingelheim', '制药'),
    ('Vita Green', '保健品'), ('CATALO', '保健品'), ('HealthWorks', '健康'),
    ('Health Watchers', '健康'), ('Healthy Plus', '健康'), ('Health Plus', '健康'),
    ('Health Food Enterprise', '健康食品'), ('Healthy Food Limited', '健康食品'),
    ('健怡坊', '健康食品'), ('Pedder Health', '健康'), ('Pro-Wellness Health Group', '健康'),
    ('Pharmacare', '医药'), ('Vega Biotech', '生物医药'), ('Biotechnology', '生物医药'),
    ('健康鞋專門店', '健康鞋/医疗辅助'), ('健髮', '生发/医疗辅助'),
    ('儷思纖體美容中心', '纤体医疗'), ('MIOGGI MediCentre', '医疗中心'),
    ('萬寧', '药房/保健连锁'), ('松本清', '药房/保健连锁'),
    ('足君好', '足疗保健'),
    # 宗教寺庙教会/宗教背景餐厅
    ('港青咖啡座', 'YMCA基督教青年会'), ('圆玄乐农素食', '道教圆玄学院'),
    ('從心素食', '宗教素食'), ('五饼二鱼', '宗教典故'), ('Peace Evangelical', '教会'),
    ('路德會', '教会'), ('Methodist Social Service', '教会社会服务'),
    ('New Moon Spiritual', '宗教'), ('Gereja Aliansi', '教会'), ('Loving Hut', '宗教素食'),
    ('Cafe Koinonia', '教会团契'), ('迦南咖啡', '宗教典故'), ('Dharma Cafe', '佛教'),
    ('Graceland', '宗教背景待确认'), ('青松觀', '道教青松观'), ('香港觀宗寺', '寺庙'),
    ('香港少林寺', '寺庙'), ('佛國密乘中心', '佛教'), ('荊冕堂', '教会'),
    ('新造的人事工', '教会'), ('Bethel', '教会'), ('恩賢 GraceYard', '教会'),
    ('Goethe-Institut', '文化机构'), ('尚然堂', '宗教堂'), ('Spiritual Gem', '宗教/灵性'),
    # 旅游旅行社
    ('香港中國旅行社', '旅行社'), ('專業旅運', '旅行社'), ('永安旅遊', '旅行社'),
    ('關心旅遊', '旅行社'), ('大航假期', '旅行社'), ('China Travel Service', '旅行社'),
    ('Travel Expert', '旅行社'), ('Kaifong Tour', '旅行社'), ('Round Service Travel', '旅行社'),
    ('Tradewinds Tours', '旅行社'), ('Supernet Travel', '旅行社'), ('泛亞遊踪', '旅行社'),
    ('中美旅業', '旅行社'), ('Town Travel Services', '旅行社'), ('Travel Centre', '旅行社'),
    ('S Travel', '旅行社'), ('Mayline Travel Services', '旅行社'),
    ('Watertours', '旅游团'), ('Traveling Muzeum', '旅行社'),
    # 教育/学校/语言/补习
    ('CAT Language', '语言学校'), ('Wall Street English', '语言学校'),
    ('EF English', '语言学校'), ('International Language Centre', '语言学校'),
    ('BMI Professional Training', '培训机构'), ('A+中文', '补习'), ('花言學府', '补习'),
    ('Teach For Hong Kong', '教育机构'), ('Juniorversity', '教育机构'),
    ('Nippon-Ryugaku', '留学机构'), ('Art of Learning', '教育'),
    # 法律
    ('DLA Piper', '律师行'), ('律師', '律师行'), ('Lawyer', '律师行'),
    ('Bright Day Divorce Consultancy', '离婚咨询/法律'),
    # 政府/社团/公共设施
    ('Community Hall', '政府社区会堂'), ('石籬社區會堂', '政府社区会堂'),
    ('Swimming Pool', '政府泳池'), ('Park Swimming Pool', '政府泳池'),
    (' Arts Accessibility Services', '社团服务'), ('香港家庭', '社团'),
    ('深青社', '社团'), ('香港中小型業主會', '协会'), ('Hong Kong Cancer Fund', '慈善基金'),
    ('香港紅十字會', '慈善'), ('捐血', '捐血站'), ('Donor', '捐血站'),
    # 殡葬/宠物善终
    ('香港寵物紀念館', '宠物殡葬'), ('常伴心寵物善終', '宠物殡葬'),
    ('Forever in Heart', '宠物殡葬'), ('殯儀', '殡葬'), ('善終服務', '殡葬'),
    # 成人用品
    ('18dsc 成人用品', '成人用品'), ('成人用品店', '成人用品'),
    # 会计/秘书
    ('會計師', '会计'), ('Accounting', '会计'), ('秘書', '秘书公司'),
    ('Company Secretary', '秘书公司'),
]

# 单独精确名（避免子串误伤）
EXACT = {
    'Shandong Health Biotech Co., Ltd': '医药健康',
    'Shenzhen Healing Biotech Co.,Ltd.': '医药健康',
    'Tung Fong Hung Medicine Co. Ltd.': '医药',
    'Viva Pharmaceutical (H.K.) Limited': '制药',
    'Orient Europharma Company Limited': '制药',
    'Yufung Pharmaceuticals & Chemicals Company Limited': '制药',
    'Healthteck Company Limited': '健康',
    'Solutions Health Care Products & Services Limited': '健康',
    'Healthworks (International) Company Ltd': '健康',
    'Catalo Natural Health Foods Ltd': '健康食品',
    'Boehringer Ingelheim Hong Kong': '制药',
}


def bad_reason(name):
    """返回 (原因, 命中词) 或 None。"""
    n = norm(name)
    for kw, why in BAD:
        if kw.lower() in n:
            return why, kw
    dec = _UNI.sub(lambda m: chr(int(m.group(1), 16)), name or '').strip()
    if dec in EXACT:
        return EXACT[dec], dec
    if (name or '').strip() in EXACT:
        return EXACT[(name or '').strip()], (name or '').strip()
    return None
