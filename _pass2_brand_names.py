# -*- coding: utf-8 -*-
r"""第二遍无监督分组人工读出的真问题：商场/Overture 服装·美容·珠宝段的国际大牌/连锁/上市公司。
逐条人工判定（名字来自 _pass2_mall_shop.txt）。本地小店、工作室、批发商、纯人名一律不在此表。
"""
# 精确公司名（与交付件完全一致的解码后名字）
BRAND_EXACT = [
    # A-B
    'A.Lange & Söhne','Abercrombie & Fitch','AESOP','Aigle','American Eagle',
    'American Eagle Outfitters','American Vintage','APM Monaco','Aveda Experience Center',
    'Baccarat','Balabala','Berluti','Birkenstock','Buccellati',
    # C-D
    'CALVIN KLEIN','Camper','Charles & Keith','Charlotte Tilbury','Chevignon',
    'chicco','Chloe Evwerett','Chrome Hearts','Club Monaco','Cole Haan GrandShøp',
    'Cotton On','Covermark','Crabtree & Evelyn','D-Mop','Daks','De Beers Jewellers',
    'DELSEY PARIS','DETERMINANT','DVF - Diane von Furstenberg','Dickson Watch & Jewellery 廸生鐘錶珠寶',
    # E-G
    'ECCO','Elegant Watch & Jewelry 三寶鐘錶珠寶','Emperor Jewellery','Emperor Jewellery 英皇珠寶',
    'EMPHASIS','Emphasis Jewellery','Ermenegildo Zegna','Erno Laszlo','Etro Boutique HONG KONG',
    'Eau Thermale Avène','Fancl','Folli Follie','Franck Muller','Geox','Georg Jensen 喬治杰生',
    'giordano ladies','Giordano 佐丹奴','Golden Goose','GU Hong Kong','GUESS','GUESS',
    # H-L
    'JOYCE','Jurlique','Kate Spade','Keen','Kérastase',"L'Oréal Paris",
    'LANCASTER','Le Labo','Le Labo Fragrances','Les Néréides PARIS','LeSportsac',
    'Li Ning','lovisa','LAC NUTRITION FOR LIFE',
    # M-N
    'Make Up For Ever','Marella','MARIMEKKO','MARITHÉ FRANCOIS GIRBAUD','MAX&Co.',
    'Melvita','MI MING MART','mothercare','MOURI','Nordace',
    # O-R
    'O.N.S / Kapok','Orogold Cosmetics','PATAGONIA',"Penhaligon's",
    'Philosophy','Phyto','POLA','RabeancoRabeanco','Repetto','ROOKIE','S.T. Dupont Paris',
    # S-Z
    'Sam Edelman','Sandro','Shanghai Tang','Shanghai Tang Outlet','Skin Laundry',
    'SoleRoom','Stefano Ricci','Stella McCartney','Swissline Hong Kong','TASAKI 塔思琦',
    'The Body Shop','The Leo Diamond','The North Face Hong Kong','TonyMoly',
    'TSL Jewellery','Versus','Vivienne Tam','Vivienne Westwood','WEEKEND MAX MARA','Whoo',
    'XOVE','Y-3','Yves Rocher','Yves Rocher Dragon Centre Store','Yves Rocher VWalk Nanchang Store',
    'Yves Rocher 大埔超級城店','Zegna Boutique (IFC Mall)','林寶堅尼','佐丹奴','正官庄',
    '6IXTY8IGHT','ba&sh','Bossini','I Studio',
    # 补充：第二遍读清单时发现漏掉的（extra_check 命中）
    'Joy & Peace','Joy and Peace','Jipi Japa','Satami','Samsonite Repair Centre','Shoesway',
    # 第四轮广谱短词盲区补漏（被 point 子串掩盖）
    'Bonpoint','Collect Point','Goobne Chicken (V Point)',
]

# 用「特征词」匹配的（名字带分店/后缀，精确表列不全）——只用明确品牌特征，避免误伤
BRAND_FEAT = [
    'yves rocher', 'shanghai tang', 'jaeger-lecoultre', 'omega watches',
    'estée lauder', 'estee lauder', 'kate spade', 'calvin klein', 'tommy hilfiger',
    'ralph lauren', 'marc jacobs', 'michael kors', 'coach', 'tiffany',
    'swarovski', 'pandora', 'apm monaco', 'givenchy', 'dior', 'chanel',
    'louis vuitton', 'hermes', 'gucci', 'prada', 'burberry', 'versace',
]

# 明确为本地实业/工作室，禁止误伤（这些名字含品牌通用词但不是大牌）
KEEP_NAMES = {
    'A.Star Leather','Ailis Wedding & Design 姊妹裙兄弟衫媽媽衫專門店','Ambersi Jewelry',
    'Hair Point','Love Pretty Beauty Company',"Ken's Watches","King'S Watch Co",
    'A & V Beauty Clinique','和記名錶珠寶','彩豐','彩豐行','彩豐行 Choi Fung Hong',
}
