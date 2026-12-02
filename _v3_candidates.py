# -*- coding: utf-8 -*-
"""第三轮人工复核：按三轮读过归纳出的高风险特征导出候选清单。
只负责把候选找出来供人工阅读判断，不做任何剔除决定。
"""
import csv, re, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SRC = r'<DELIVERABLES_DIR>\20261202_10000.csv'
OUT = r'<DELIVERABLES_DIR>\_v3_candidates.txt'

_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')

# (特征词, 归类)  —— 只做初筛候选，人工逐条确认
PAT = [
    # 政府/公共设施
    ('Green@', '政府回收点'), ('greens@', '政府回收点'), ('回收', '政府回收/环保'),
    ('體育館', '政府体育馆'), ('体育馆', '政府体育馆'), ('Sports Centre', '政府体育馆'),
    ('Gymnasium', '政府体育馆'), ('運動場', '政府运动场'), ('遊樂場', '政府游乐场'),
    ('街市', '政府街市'), ('Civic Centre', '政府社区中心'), ('Community Hall', '政府会堂'),
    ('公共屋邨', '公共屋邨'), ('Estate', '屋邨/屋苑'), ('公廁', '政府公厕'),
    ('Job Centre', '政府就业中心'), ('就業', '就业中介'), ('水塘', '政府水利设施'),
    ('水庫', '政府水利设施'), ('Bridge', '桥/公共设施'), ('大桥', '桥/公共设施'),
    # 健身/运动/舞蹈/瑜伽/武道
    ('Fitness', '健身中心'), ('24Fitness', '健身中心'), ('Gym', '健身中心'),
    ('Yoga', '瑜伽'), ('瑜伽', '瑜伽'), ('Pilates', '普拉提'),
    ('武術', '武术'), ('武道', '武道'), ('道場', '道场'), ('空手道', '武道'),
    ('柔道', '武道'), ('跆拳道', '武道'), ('Dance', '舞蹈'), ('舞蹈', '舞蹈'),
    ('Climbing', '攀岩'), ('潛水', '潜水'), ('Diving', '潜水'),
    # 宗教
    ('Grace', '宗教'), ('Boaz', '宗教'), ('Promised', '宗教'),
    ('教會', '教会'), ('教會', '教会'), ('教堂', '教堂'), ('寺', '寺庙'),
    (' Gospel', '教会'), ('Evangelical', '教会'), ('Christian', '教会'),
    (' Christ', '教会'), ('Bethel', '教会'), ('教會', '教会'),
    ('道堂', '宗教堂'), ('靜觀', '宗教'), ('靈修', '宗教'),
    # 上市公司/大企业/公用事业
    ('Gas Company', '公用事业/上市'), ('Mead Johnson', '跨国大企业'),
    ('China Unicom', '上市电讯'), ('中國聯通', '上市电讯'), ('China Mobile', '上市电讯'),
    ('China Telecom', '上市电讯'), ('China Shipping', '上市航运'),
    ('Maersk', '跨国大企业'), ('Coca-Cola', '跨国大企业'), ('Tait (Hk)', '上市大昌行'),
    ('Kraft Foods', '跨国大企业'), ('H KT', '上市电讯'), ('PCCW', '上市电讯'),
    ('港燈', '公用事业'), ('中華電力', '公用事业'), ('中電', '公用事业'),
    # 传媒/电视台
    ('Now TV', '传媒电视'), ('Television', '传媒电视'), ('電視台', '传媒电视'),
    ('電訊', '电讯'), ('Broadcast', '传媒'),
    # 包车/运输/接送
    ('包車', '包车运输'), ('Transportation', '运输'), ('接送', '接送服务'),
    # 招聘/人力中介
    ('招聘', '招聘中介'), ('Employment', '招聘中介'), ('人力', '人力中介'),
    # 医疗/诊所/足疗保健
    ('Dr.', '医生诊所'), ('Doctor', '医生诊所'), ('診所', '诊所'), ('Clinic', '诊所'),
    ('Medical', '医疗'), ('medical', '医疗'), ('藥房', '药房'), ('Pharmacy', '药房'),
    ('足療', '足疗保健'), ('沐足', '足疗保健'), ('足浴', '足疗保健'),
    ('養生', '养生保健'), ('保健', '保健'), ('理療', '理疗'),
    # 金融/银行/保险/会计/律师/秘书
    ('銀行', '银行金融'), ('Bank', '银行金融'), ('金融', '金融'),
    ('Insurance', '保险'), ('保险', '保险'), ('會計', '会计'), ('Accounting', '会计'),
    ('律師', '律师'), ('Lawyer', '律师'), ('秘書', '秘书公司'), ('Secretary', '秘书公司'),
    # 殡葬
    ('殯儀', '殡葬'), ('善終', '殡葬'), ('紀念館', '纪念馆'),
]

rows = []
with open(SRC, 'r', encoding='utf-8-sig', newline='') as f:
    rd = csv.DictReader(f)
    for i, r in enumerate(rd, 1):
        name = dec(r.get('公司名稱', ''))
        low = name.lower()
        hits = [why for kw, why in PAT if kw.lower() in low]
        if hits:
            rows.append((i, r.get('類別', ''), name, '；'.join(dict.fromkeys(hits)), r.get('數據源', '')))

with open(OUT, 'w', encoding='utf-8') as f:
    f.write('行号|类别|公司名|候选原因|来源\n')
    for x in rows:
        f.write('%d|%s|%s|%s|%s\n' % x)

from collections import Counter
c = Counter()
for x in rows:
    for why in x[3].split('；'):
        c[why] += 1
print('候选总数', len(rows), '->', OUT)
for k, v in c.most_common():
    print('  %s: %d' % (k, v))
