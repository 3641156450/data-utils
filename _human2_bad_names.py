# -*- coding: utf-8 -*-
"""xxxxxxx：xxxxxxxxcompanyx（xxxxxx）。

xxxxx（xxxxxxx），xxxxxx。
xx RG xxxxxxxcompanyxx \\uXXXX xx，xxxxxxxx。
"""
import re

_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')


def norm(s):
    """xcompanyxxx \\uXXXX xxxtoLowerCase，xxxxxx。"""
    s = _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
    return s.lower()


#
BAD = [
#
    ('xxbank', 'bank/finance'), ('xxbank', 'bank/finance'), ('xxfinance', 'financeinsurance'),
    ('MoneyGram', 'xx/finance'), ('Jojocash', 'financexx'), ('Crypto Panda', 'xxxx'),
    ('TMPayment', 'xx/finance'), ('X Pay Region', 'xx/finance'),
    ('Morgan Stanley', 'xx/finance'),
#
    ('the regionxx', 'realestate'), ('xxxx', 'realestate'), ('xxxx', 'realestate'),
    ('Professional Properties', 'realestate'), ('72 Real Estate', 'realestate'),
    ('xxxxxxx', 'realestate'), ('xxxx', 'realestate'), ('Lai Sun Development', 'realestate'),
    ('xxxxx', 'realestate'), ('xx xxxx', 'realestate'), ('xxxxx', 'realestate'),
    ('xxxxxx', 'realestate'), ('Asia Food & Properties', 'realestate/xx'),
    ('xxrealestate', 'realestate'), ('xxx', 'realestate'), ('xxxx', 'xxxx'),
#
    ('Smith & Nephew', 'medicalxx'), ('Korea Red Ginseng', 'xxx'),
    ('xxx', 'xmed/xx'), ('Eu Yan Sang', 'xmed/xx'), ('Wai Yuen Tong', 'xmed/xx'),
    ('xxx', 'xmed/xx'), ('xxpharmacy', 'pharmacy'), ('xxxmedclinic', 'xxclinic'),
    ('xxxxx', 'xmed'), ('Hoi Tin Tong', 'xxx/xx'), ('xxx', 'xxx'),
    ('xxxxxxx', 'xxxx'), ('xx', 'xxxx'), ('ProDerma', 'medscixx'),
    ('ApexHealth', 'xxmedical'), ('Pedorthic', 'xxmedical'), ('xxxx', 'xx'),
    ('Faroma Beauty', 'xxxx'), ('Uno Beauty and Health', 'xx'),
    ('xxxxxx', 'xxmed'), ('Chiu May Li Moira Doctors', 'doctorclinic'),
    ('Dr. To Wai Hung', 'doctor'), ('xxxxx', 'xxxx'), ('xxxxxx', 'xxxx'),
    (' Sante Young Organic Barley', 'xx'), ('xxx xxxx', 'xxxx'),
    ('Deli-Care', 'xx'), ('xxmedx', 'xx'), ('xxxxx', 'xxxx'),
    ('xxxxx', 'xxxx'), ('Jebsen Medicine', 'xmed'), ('Q-Med International', 'xmed'),
    ('May Li Herb', 'xxmed'), ('Humanasa', 'xxxmedical'), ('Endoscopy', 'xxxmedical'),
    ('Sino Biopharmaceutical', 'pharma'), ('Boehringer Ingelheim', 'pharma'),
    ('Vita Green', 'xxx'), ('CATALO', 'xxx'), ('HealthWorks', 'xx'),
    ('Health Watchers', 'xx'), ('Healthy Plus', 'xx'), ('Health Plus', 'xx'),
    ('Health Food Enterprise', 'xxxx'), ('Healthy Food Limited', 'xxxx'),
    ('xxx', 'xxxx'), ('Pedder Health', 'xx'), ('Pro-Wellness Health Group', 'xx'),
    ('Pharmacare', 'xmed'), ('Vega Biotech', 'xxxmed'), ('Biotechnology', 'xxxmed'),
    ('xxxxxx', 'xxx/medicalxx'), ('xx', 'xx/medicalxx'),
    ('xxxxxxxx', 'xxmedical'), ('MIOGGI MediCentre', 'medicalxx'),
    ('xx', 'pharmacy/xxxx'), ('xxx', 'pharmacy/xxxx'),
    ('xxx', 'xxxx'),
#
    ('xxxxx', 'YMCAxxxxxx'), ('xxxxxx', 'xxxxcollege'),
    ('xxxx', 'religionxx'), ('xxxx', 'religionxx'), ('Peace Evangelical', 'church'),
    ('xxx', 'church'), ('Methodist Social Service', 'churchxxxx'),
    ('New Moon Spiritual', 'religion'), ('Gereja Aliansi', 'church'), ('Loving Hut', 'religionxx'),
    ('Cafe Koinonia', 'churchxx'), ('xxxx', 'religionxx'), ('Dharma Cafe', 'xx'),
    ('Graceland', 'religionxxxxx'), ('xxx', 'xxxxx'), ('the regionxxx', 'temple'),
    ('the regionxxx', 'temple'), ('xxxxxx', 'xx'), ('xxx', 'church'),
    ('xxxxxx', 'church'), ('Bethel', 'church'), ('xx GraceYard', 'church'),
    ('Goethe-Institut', 'xxxx'), ('xxx', 'xchurch'), ('Spiritual Gem', 'religion/xx'),
#
    ('the regionxxxxx', 'xxx'), ('xxxx', 'xxx'), ('xxxx', 'xxx'),
    ('xxxx', 'xxx'), ('xxxx', 'xxx'), ('China Travel Service', 'xxx'),
    ('Travel Expert', 'xxx'), ('Kaifong Tour', 'xxx'), ('Round Service Travel', 'xxx'),
    ('Tradewinds Tours', 'xxx'), ('Supernet Travel', 'xxx'), ('xxxx', 'xxx'),
    ('xxxx', 'xxx'), ('Town Travel Services', 'xxx'), ('Travel Centre', 'xxx'),
    ('S Travel', 'xxx'), ('Mayline Travel Services', 'xxx'),
    ('Watertours', 'xxx'), ('Traveling Muzeum', 'xxx'),
#
    ('CAT Language', 'xxschool'), ('Wall Street English', 'xxschool'),
    ('EF English', 'xxschool'), ('International Language Centre', 'xxschool'),
    ('BMI Professional Training', 'trainingxx'), ('A+xx', 'xx'), ('xxxx', 'xx'),
    ('Teach For Region', 'educationxx'), ('Juniorversity', 'educationxx'),
    ('Nippon-Ryugaku', 'xxxx'), ('Art of Learning', 'education'),
    # law
    ('DLA Piper', 'lawyerx'), ('lawyer', 'lawyerx'), ('Lawyer', 'lawyerx'),
    ('Bright Day Divorce Consultancy', 'xxxx/law'),
#
    ('Community Hall', 'governmentxxxx'), ('xxxxxx', 'governmentxxxx'),
    ('Swimming Pool', 'governmentxx'), ('Park Swimming Pool', 'governmentxx'),
    (' Arts Accessibility Services', 'xxxx'), ('the regionxx', 'xx'),
    ('xxx', 'xx'), ('the regionxxxxxx', 'association'), ('Region Cancer Fund', 'xxfund'),
    ('the regionxxxx', 'xx'), ('xx', 'xxx'), ('Donor', 'xxx'),
#
    ('the regionxxxxx', 'xxfuneral'), ('xxxxxxx', 'xxfuneral'),
    ('Forever in Heart', 'xxfuneral'), ('xx', 'funeral'), ('xxxaffairs', 'funeral'),
#
    ('18dsc xxxx', 'xxxx'), ('xxxxx', 'xxxx'),
#
    ('accountant', 'xx'), ('Accounting', 'xx'), ('secretary', 'secretarycompany'),
    ('Company Secretary', 'secretarycompany'),
]

#
EXACT = {
    'Shandong Health Biotech Co., Ltd': 'xmedxx',
    'Shenzhen Healing Biotech Co.,Ltd.': 'xmedxx',
    'Tung Fong Hung Medicine Co. Ltd.': 'xmed',
    'Viva Pharmaceutical (H.K.) Limited': 'pharma',
    'Orient Europharma Company Limited': 'pharma',
    'Yufung Pharmaceuticals & Chemicals Company Limited': 'pharma',
    'Healthteck Company Limited': 'xx',
    'Solutions Health Care Products & Services Limited': 'xx',
    'Healthworks (International) Company Ltd': 'xx',
    'Catalo Natural Health Foods Ltd': 'xxxx',
    'Boehringer Ingelheim Region': 'pharma',
}


def bad_reason(name):
    """xx (xx, xxx) x None。"""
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
