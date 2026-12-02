# -*- coding: utf-8 -*-
"""第三轮补入条目人工复核：确认有问题的公司名（解码小写后精确匹配）。"""
from _human2_bad_names import norm

# 本轮补入 173 条逐条读后，按"非常确定没问题才留"口径剔这些
ADDED_BAD = [
    '麥花臣場館 macpherson stadium',      # 体育场馆/公共设施
    'top bowl tenpin bowling',             # 娱乐场所
    '鳳慈就業資源中心 fung tsz employment resource centre',  # 就业服务中心
    'ma por properties agency',            # 地产代理
    '李達三葉耀珍伉儷李本俊會議大樓 li dak sum yip yio chin kenneth li conference lodge',  # 机构会议大楼
    'kehong biology (hk) co., limited',    # 生物医药
    'dr. lai chi lun',                     # 医生诊所
    'airwallex',                           # 跨境支付/金融
    'hong kong aerospace satellite tracking and control limited',  # 政府/科研机构
    'sheraton valuers ltd',                # 估值/地产金融
    '加德士 caltex',                       # 跨国石油巨头
    '路加有限公司',                        # 宗教人名关联，拿不准
    '大和堂 tai wo tang',                  # 中医馆字号，拿不准
]
_BAD_SET = {norm(x) for x in ADDED_BAD}

def is_added_bad(name):
    return norm(name) in _BAD_SET
