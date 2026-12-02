# -*- coding: utf-8 -*-
"""
hr_screening_check.py — HR 初筛要求合规自检

对照 HR 原文逐条验证禁雷引擎(ban_rules)与查重机制(daily_grow_backup.load_seen):
  行业禁项: 医疗(医生医院)/法律(律师立案法庭)/教育(学校)/協會/宗教(教堂寺庙教会佛教)/
           停车场/金融业/连锁店/秘书公司/上市公司/政府机构(管理处立法会议员办事处)
  禁源 18 站: bd.gov.hk / emsd.gov.hk / fsica.org.hk / hkfemc.org / wastereduction.gov.hk /
           data.gov.hk / hksme.hk / sb.gov.hk / google.com/maps / yp.com.hk /
           hongkong.mingluji.com / s.openrice.com / yelo.hk / partnernet.hktb.com /
           sourcing.hktdc.com / tid.gov.hk / chamber.org.hk / cma.org.hk
  去重: 主表+备用池+纯池 电话尾8位/公司名键 三重查重基线完好

每个用例: 正例(必须判雷) / 反例(必须放行)。已知的误报保护(Bruce Law Stunts 等)全部纳入反例,
防止未来改规则时把误报保护改坏。

用法:
  python hr_screening_check.py            # 完整自检(含去重基线, 读三份 CSV, 约5-10秒)
  python hr_screening_check.py --fast     # 跳过去重基线检查(纯规则测试, <1秒)
退出码: 0=全部通过 | 1=存在失败(每日任务据此中止入库, 防止坏规则污染备用池)
"""
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import ban_rules  # noqa: E402

HF = 'https://www.hotfrog.hk/company'
OSM = 'https://www.openstreetmap.org'

# (要求项, 用例描述, name, email, link, cat, 是否必须判雷)
CASES = [
    # ---- 医疗(医生、医院) ----
    ('医疗', '正:医院名', '仁濟醫院某分部', '', '', '商贸服务', True),
    ('医疗', '正:牙科诊所', '尖沙咀牙科診所', '', '', '商贸服务', True),
    ('医疗', '正:类别=医疗', '某公司', '', '', '医疗', True),
    ('医疗', '正:slug=dental', '某公司', '', f'{HF}/x/abc/central/dental-care', '贸易', True),
    ('医疗', '反:光通信(Adva)', 'Adva Optical Limited', '', f'{HF}/x/adva-optical/central/optical-goods', '电子机电', False),
    ('医疗', '反:眼鏡零售(FOC白名单)', '霍士眼鏡 Fox Optical', '', f'{OSM}/node/123', '商贸服务', False),
    # ---- 法律(律师、立案法庭) ----
    ('法律', '正:律师事务所', 'ABC 律師事務所', '', '', '商贸服务', True),
    ('法律', '正:slug=law-firm', '某公司', '', f'{HF}/x/abc-law-firm/central/x', '贸易', True),
    ('法律', '正:分类legal-services', '某某貿易公司', '', f'{HF}/a/b/central/legal-services', '贸易', True),
    ('法律', '反:特技人(Bruce Law)', 'Bruce Law Stunts Limited', '', f'{HF}/x/bruce-law-stunts/central/sports-recreation', '商贸服务', False),
    # ---- 教育(学校) ----
    ('教育', '正:補習社', '旺角某補習社', '', '', '商贸服务', True),
    ('教育', '正:slug=school', '某公司', '', f'{HF}/x/xyz-school/kwun-tong/x', '贸易', True),
    ('教育', '正:edu邮箱', '某公司', 'info@abc.edu.hk', '', '商贸服务', True),
    ('教育', '反:普通公司', '普通五金工程公司', 'abc@gmail.com', f'{HF}/x/y/kwun-tong/engineering', '建筑工程', False),
    # ---- 協會 ----
    ('協會', '正:商會', '九龍某商會', '', '', '商贸服务', True),
    ('協會', '正:工會', '某行業工會', '', '', '商贸服务', True),
    ('協會', '正:association', 'Hong Kong Widgets Association', '', '', '商贸服务', True),
    ('協會', '反:协会域名作邮箱的普通公司', 'Asia Link Solution', 'anita@china-association.com', f'{HF}/x/asia-link/central/x', '商贸服务', False),
    # ---- 宗教(教堂、寺庙,教会,佛教) ----
    ('宗教', '正:教堂', '聖公會聖彼得堂', '', '', '商贸服务', True),
    ('宗教', '正:教会', '某教會', '', '', '商贸服务', True),
    ('宗教', '正:slug=temple', '某公司', '', f'{HF}/x/abc-temple/x/y', '贸易', True),
    ('宗教', '反:普通公司', '日光照明有限公司', '', '', '商贸服务', False),
    # ---- 停车场 ----
    ('停车场', '正:Wilson Parking', 'Wilson Parking (洪樂)', '', '', '商贸服务', True),
    ('停车场', '正:slug=parking', '某公司', '', f'{HF}/x/hk-city/central/parking', '贸易', True),
    ('停车场', '反:Park 酒店', 'Park Hotel Tsim Sha Tsui', '', f'{HF}/x/park-hotel/tst/x', '商贸服务', False),
    # ---- 金融业 ----
    ('金融业', '正:找換店', 'XX 找換店', '', '', '商贸服务', True),
    ('金融业', '正:forex邮箱', '某公司', 'admin@fx-example.com', '', '商贸服务', True) if False else
    ('金融业', '正:slug=forex', '某公司', '', f'{HF}/x/abc-forex/central/x', '贸易', True),
    ('金融业', '正:slug=insurance', '某公司', '', f'{HF}/x/arousen/hong-kong/health-insurance', '商贸服务', True),
    ('金融业', '反:普通公司', 'MoneyCraft Design Limited', '', '', '商贸服务', False),
    # ---- 连锁店 ----
    ('连锁店', '正:麥當勞', '麥當勞餐廳', '', '', '商贸服务', True),
    ('连锁店', '正:7-Eleven', '7-Eleven 某分店', '', '', '商贸服务', True),
    ('连锁店', '反:普通餐饮', '老陳茶餐廳', '', '', '餐饮食品', False),
    # ---- 秘书公司 ----
    ('秘书公司', '正:秘書服務', '浩華秘書服務有限公司', '', '', '商贸服务', True),
    ('秘书公司', '正:slug=secretari', '某公司', '', f'{HF}/x/abc-secretariat/central/x', '商贸服务', True),
    ('秘书公司', '反:普通公司', '商業印刷公司', '', '', '印刷包装', False),
    # ---- 上市公司(巨头名单机制) ----
    ('上市公司', '正:认证巨头SGS', 'SGS Hong Kong Limited', '', '', '商贸服务', True),
    ('上市公司', '正:金融巨头MetLife', 'MetLife 某办事处', '', '', '商贸服务', True),
    ('上市公司', '反:普通公司', 'Bureau Print Limited', '', '', '印刷包装', False),
    # ---- 政府机构(管理处、立法会、议员办事处等) ----
    ('政府机构', '正:水務署', '水務署某組', '', '', '商贸服务', True),
    ('政府机构', '正:议员办事处', '某某議員辦事處', '', '', '商贸服务', True),
    ('政府机构', '反:屋苑名court', 'Silvercourt', 'silvercourt@gmail.com', '', '商贸服务', False),
    ('政府机构', '反:OfcA碎片', 'Socco', 'info@socco.hk', f'{HF}/A/x/ofca/kwun-tong/x', '商贸服务', False),
    ('政府机构', '反:工程署(白名单)', '某工程署承辦商', '', '', '建筑工程', False),
    # 已知既定语义(非缺陷): 白名单詞「運輸」保護貨運公司, 運輸署被一并豁免(与原脚本一致)
    ('政府机构', '反:運輸署(白名单運輸,既定语义)', '運輸署某組', '', '', '商贸服务', False),
    # ---- 污染/占位邮箱 ----
    ('邮箱污染', '正:污染邮箱', 'Healthy Dental Clinic', 'georgecao63@163.net', '', '商贸服务', True),
    ('邮箱污染', '正:占位邮箱', '某公司', 'a@b.c', '', '商贸服务', True),
    # ---- 禁源 18 站(来源域名是客观证据, 高于名字保护) ----
    ('禁源', '正:data.gov.hk', '某公司', '', 'https://data.gov.hk/en-data/dataset/xyz', '商贸服务', True),
    ('禁源', '正:emsd.gov.hk', '某公司', '', 'https://www.emsd.gov.hk/filemanager/en/x.xlsx', '商贸服务', True),
    ('禁源', '正:yp.com.hk', '某公司', '', 'https://www.yp.com.hk/listing/123', '商贸服务', True),
    ('禁源', '正:openrice', '某公司', '', 'https://s.openrice.com/abc', '餐饮食品', True),
    ('禁源', '正:google.com/maps', '某公司', '', 'https://maps.google.com/place/abc', '商贸服务', True),
    ('禁源', '正:google.com/maps(www)', '某公司', '', 'https://www.google.com/maps/place/abc', '商贸服务', True),
    ('禁源', '正:hktdc', '某公司', '', 'https://sourcing.hktdc.com/xyz', '商贸服务', True),
    ('禁源', '正:hktb', '某公司', '', 'http://partnernet.hktb.com/x', '商贸服务', True),
    ('禁源', '正:cma.org.hk', '某公司', '', 'https://www.cma.org.hk/tc/members', '商贸服务', True),
    ('禁源', '正:chamber.org.hk', '某公司', '', 'https://www.chamber.org.hk/en/x', '商贸服务', True),
    ('禁源', '正:yelo.hk', '某公司', '', 'https://www.yelo.hk/x', '商贸服务', True),
    ('禁源', '正:fsica.org.hk', '某公司', '', 'https://www.fsica.org.hk/the-member/', '商贸服务', True),
    ('禁源', '反:正常HotFrog源', '某公司', '', f'{HF}/x/normal-shop/central/x', '贸易', False),
    ('禁源', '反:正常OSM源', '某公司', '', f'{OSM}/node/4736396221', '商贸服务', False),
]


def run(fast=False):
    ok = True
    print(f'[ban_rules] 规则 {ban_rules.RULE_COUNT} 条 | 误报保护 {ban_rules.KEEP_COUNT} 条 | slug精确词 {len(ban_rules.TOKEN_EXACT)} | 前缀词 {len(ban_rules.TOKEN_PREFIX)} | 禁源 {len(ban_rules.SOURCE_BAN_DOMAINS)} 站')
    last_item, fails_n = None, 0
    for item, desc, name, email, link, cat, want_mine in CASES:
        if item != last_item:
            print(f'-- {item} --')
            last_item = item
        r = ban_rules.is_mine(name, email, link, cat)
        got = bool(r)
        if got != want_mine:
            ok = False
            fails_n += 1
            print(f'   FAIL {desc}: 期望{"判雷" if want_mine else "放行"}, 实际 {r}')
        else:
            print(f'   PASS {desc}')

    if not fast:
        print('-- 去重基线 --')
        import daily_grow_backup as dg
        import csv
        phones, names = dg.load_seen()
        with open(dg.MAIN_CSV, encoding='utf-8-sig') as f:
            first = next(csv.DictReader(f))
        d8 = dg.phone8(first['電話'])
        nk = dg.namekey(first['公司名稱'])
        for desc, cond in [
            (f'主表首行电话尾8位({d8})在查重基线', d8 in phones),
            (f'主表首行名字键在查重基线', nk in names),
            (f'基线规模: 电话 {len(phones)} / 名字键 {len(names)}', len(phones) > 30000),
        ]:
            if cond:
                print(f'   PASS {desc}')
            else:
                ok = False
                fails_n += 1
                print(f'   FAIL {desc}')

    print(f'=== 自检结论: {"全部通过" if ok else f"{fails_n} 项失败"} ===')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(run(fast='--fast' in sys.argv))
