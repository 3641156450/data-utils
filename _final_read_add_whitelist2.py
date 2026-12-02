# -*- coding: utf-8 -*-
r"""最后一次复核第二轮（广谱兜底）补入白名单：11 条人工逐条读过的明确实业。

用于替换广谱扫描剔除的 11 条（添好运连锁 + 东芝/日立/松下跨国 + Coach/
Skechers/Dyson/Givenchy 大牌 + 太二连锁 + 康宝莱直销）。
只保留明确实业，按公司名 norm 匹配候选池。
"""

ADD_NAMES = [
    'rapee-living',                 # 家居用品
    '永球工程',                      # 建筑工程
    'plan house building materials studio',  # 建材
    '偉達裝飾工程公司',               # 装饰工程
    'some thingsss glass studio',   # 玻璃工作室
    'ming ho materials',            # 建材材料
    '華藝建材有限公司',              # 建材
    'lo kong textiles ltd',         # 纺织
    '永和瓷磚建材',                  # 瓷砖建材
    '好易織毛冷 dk yarn',            # 毛线纺织
    '美工房',                        # 电子机电/工艺
]
