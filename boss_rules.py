# -*- coding: utf-8 -*-
"""上司规则唯一权威模块 (2026-12-02).

所有做事脚本(daily_grow_backup / make_delivery / rescreen_delivery /
suppression_filter 的调用方)必须 import 本模块取规则, 不在各自脚本里
重复 hardcode。规则只改这里一处, 全线生效。

逐字原话见 HR初筛对照表.md 第一节; 本模块存的是可执行常量, 逐字存档
以 BOSS_QUOTES 保留。改规则前先核对 HR初筛对照表.md 第一节原话。
"""
import re
from datetime import datetime

# =====================================================================
# 一、上司 8 条原话(逐字, 一字不改; 与 HR初筛对照表.md 第一节一致)
# =====================================================================
BOSS_QUOTES = {
    1: "工作内容是收集香港中小企业的固话、手机号，邮箱。不需要香港黄页、金融业、秘书公司、学校、政府机构，以及上市公司。所提供的数据都需要自行先去重，数据源需要自己找，我们不提供。",
    2: "如果只有邮箱、没电话的数据我们是不需要的，电话是必需的，如果邮箱不方便采集，可以不提供。\n同一间公司有多个号码，或同一公司有多间分店，都只计算为1条数据。",
    3: "我们没有指定的网址，最好都是实业，可以自己寻找数据源先自行爬取，有数据联系提供excel 表即可",
    4: "不需要的网站（见 SITE_TABLE_25，截图 1c7a20b7）",
    5: "以下行业及来源的数据均无需采集，且需自行提前去重：\n医疗（医生、医院）、法律（律师、立案法庭）、教育（学校）、宗教（教堂）、金融、秘书公司、上市公司，以及政府机构（含立法会、议员办事处等）、香港黄页数据，OpenRice 数据我们已有，是不需要的",
    6: "不需要的網站數據（见 BANNED_SITES_18）",
    7: "需要同你之前提交過的數據去重，并且要是新數據源",
    8: "截图 15:47 逐字可见：和佢解樣，因為佢數據有很多我們唔需要的行業同我哋數據嚴重（图在「严重」处截断，「重复」为推断非图上字）",
}

# =====================================================================
# 二、18 禁源站(原话第6条, 逐字域名)
# =====================================================================
BANNED_SITES_18 = [
    'bd.gov.hk', 'emsd.gov.hk', 'fsica.org.hk', 'hkfemc.org',
    'wastereduction.gov.hk', 'data.gov.hk', 'hksme.hk', 'sb.gov.hk',
    'google.com/maps', 'yp.com.hk', 'mingluji.com', 's.openrice.com',
    'yelo.hk', 'partnernet.hktb.com', 'sourcing.hktdc.com', 'tid.gov.hk',
    'chamber.org.hk', 'cma.org.hk',
]

# =====================================================================
# 三、25 行禁用网站表(原话第4条截图逐字; 保留原图拼写不纠错)
#     三列: 名稱名稱 / 來源類型 / 網址; 空网址行为 ''; OpenRice 非URL
# =====================================================================
SITE_TABLE_25 = [
    ('香港屋宇署注册小型工程承建商名册', '政府註冊名冊 (屋宇署)', 'https://www.bd.gov.hk/en/resources/online-tools/registers-search/registrationsearch.html'),
    ('香港屋宇署注册一般建筑承建商名册', '政府註冊名冊 (屋宇署)', 'https://www.bd.gov.hk/en/resources/online-tools/registers-search/registrationserach.html'),
    ('香港机电工程署注册电力承建商名册', '政府註冊名冊 (EMSD)', 'https://www.emsd.gov.hk/filemanager/en/content_458/dataset/registered_electrical_contractor.xlsx'),
    ('香港机电工程署注册气体工程承办商名册', '政府註冊名冊 (EMSD)', 'https://www.emsd.gov.hk/filemanager/en/content_227/dataset/overall_rgccsv'),
    ('香港机电工程署注册升降机及自动梯承办商名册', '政府註冊名冊 (EMSD)', 'https://www.emsd.gov.hk/'),
    ('EMSD 注册电业承办商', '政府註冊名冊 (EMSD)', 'https://www.emsd.gov.hk/filemanager/en/content_458/dataset/registered_electrical_contractor.xlsx'),
    ('EMSD 注册车辆维修工场', '政府註冊名冊 (EMSD)', 'https://www.emsd.gov.hk/filemanager/en/content_650/dataset/registered_vehicle_maintenance_workshops.csv'),
    ('EMSD 注册气体工程承办商', '政府註冊名冊 (EMSD)', 'https://www.emsd.gov.hk/filemanager/en/content_227/dataset/overall_rgccsv'),
    ('EMSD 公开注册名册', '政府註冊名冊 (EMSD)', 'https://www.emsd.gov.hk/'),
    ('香港消防设备商会 FSICA 会员名录', '商會會員名錄 (FSICA)', 'https://www.fsica.org.hk/the-member/life-and-corporate-members/'),
    ('香港机电商会 HKFEMC 会员名录', '商會會員名錄 (HKFEMC)', 'https://hkfemc.org/member'),
    ('香港环保署香港收集商及回收商名录', '政府回收名錄 (環境保護署)', 'https://www.wastereduction.gov.hk/en-hk/industry-support/hong-kong-collector-recycler-directory'),
    ('Buildings Department 注册承建商/专业人士公司', '政府開放數據', 'https://data.gov.hk/en-data/dataset/hk-bd-opendata-register-of-buildings-department'),
    ('DH 持牌药商', '政府牌照名冊', 'https://data.gov.hk/en-data/dataset/hk-dh-dh-do-hk-do-licensed-drug-dealer'),
    ('HAD 持牌酒店及宾馆', '政府牌照名冊', 'https://data.gov.hk/en-data/dataset/hk-had-json1-licensed-hotels-and-guesthouses'),
    ('Marine Department 香港航运目录', '政府目錄', 'https://data.gov.hk/en-data/dataset/hk-md-mardep-shipping-directory-of-hong-kong'),
    ('OFCA 无线电经销商牌照', '政府牌照名冊', 'https://data.gov.hk/en-data/dataset/hk-ofca-ofca-dataset-2'),
    ('Security Bureau 持牌保安公司', '政府牌照名冊', 'https://data.gov.hk/en-data/dataset/hk-sb-sbsgia-sb-sbsgia-sec-com-list'),
    ('香港中小企業聯合會', '中小企平台', 'https://www.hksme.hk/about_name'),
    ('香港保安及护卫管理委员会持牌安防系统公司名册', '政府牌照名冊', ''),
    ('香港通讯事务管理局无线电商牌照名册', '政府牌照名冊', ''),
    ('Google Maps 香港公开商家资料', '公開商家資料', 'https://www.google.com/maps'),
    ('香港黄页', '公開商家資料', 'https://www.yp.com.hk'),
    ('香港工商企业名录', '公開商家資料', 'https://hongkong.mingluji.com'),
    ('OpenRice', '公開商家資料', '外賣App'),
]

# =====================================================================
# 四、禁行业(原话第1/5条) —— 由 ban_rules.py 执行, 此处存清单供核对
#     注: 協會/停车场/连锁/宗教(寺庙教会佛教)为转述扩展, 非第5条逐字, 按更严执行
# =====================================================================
BANNED_INDUSTRIES = [
    '医疗(医生/医院)', '法律(律师/立案法庭)', '教育(学校)', '宗教(教堂)',
    '金融', '秘书公司', '上市公司', '政府机构(含立法会/议员办事处)',
    '香港黄页', 'OpenRice',
]
BANNED_INDUSTRIES_EXTENDED = ['協會', '停车场', '连锁店', '宗教(寺庙/教会/佛教)']

# =====================================================================
# 五、可执行口径常量(原话逐条落地)
# =====================================================================
PHONE_REQUIRED = True          # 第2条: 电话必需, 只有邮箱不要
EMAIL_OPTIONAL = True          # 第2条: 邮箱不方便可不提供
DEDUP_COMPANY_ONE_ROW = True   # 第2条: 同公司多号码/多分店只算1条
DEDUP_AGAINST_DELIVERED = True # 第7条: 与已提交数据去重(抑制表)
REQUIRE_NEW_SOURCE = True      # 第7条: 要新数据源(口径歧义见 HR初筛对照表 缺口B)
PREFER_REAL_BUSINESS = True    # 第3条: 最好实业
DELIVER_AS_EXCEL = True        # 第3条: 提供 excel 表

# 邮箱域铁证(禁行业判定, pre-KEEP 直接拦)
BANNED_EMAIL_DOMAINS = ('.org.hk', '.edu.hk', '.gov.hk')

# 命名规范(2026-12-02 用户定): YYYYMMDD_数量.xlsx/.csv, 无任何前缀
def delivery_name(n, date=None, ext='xlsx'):
    """按规范生成交付件文件名: 20261202_10000.xlsx (date 可 datetime/str/None)"""
    if date is None:
        d = datetime.now().strftime('%Y%m%d')
    elif hasattr(date, 'strftime'):
        d = date.strftime('%Y%m%d')
    else:
        digits = re.sub(r'\D', '', str(date))
        d = digits[:8] if len(digits) >= 8 else str(date)
    return f'{d}_{n}.{ext.lstrip(".")}'

# 公司实体键(第2条): 去公司后缀后比对, 抓 "Panash Limited" vs "Panash"
_SUFFIX_RE = re.compile(r'(limited|ltd|company|co|inc|corporation|corp|hk|hongkong)', re.I)

def company_key(s):
    s = re.sub(r'[\s()（）\-—&.,]', '', (s or '').lower())
    s = _SUFFIX_RE.sub('', s)
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', s)

# =====================================================================
# 六、自检: 规则完整性(避免规则被误删/漏改)
# =====================================================================
def audit():
    """返回 (ok, 问题列表). 检查权威规则内部一致 + 关键常量齐全."""
    issues = []
    if sorted(BOSS_QUOTES) != list(range(1, 9)):
        issues.append('8 条原话不全')
    if len(BANNED_SITES_18) != 18:
        issues.append(f'18 禁源站数量异常: {len(BANNED_SITES_18)}')
    if len(SITE_TABLE_25) != 25:
        issues.append(f'25 行表数量异常: {len(SITE_TABLE_25)}')
    if not all(len(t) == 3 for t in SITE_TABLE_25):
        issues.append('25 行表存在非三列项')
    # 25 行表里的 URL 应全部落在 18 站域名内(空栏/OpenRice 除外).
    # 18 站含路径型条目(google.com/maps), 故用完整 URL 子串匹配, 不只比 host.
    uncovered = []
    for name, typ, url in SITE_TABLE_25:
        u = (url or '').lower()
        if u.startswith('http') and not any(s in u for s in BANNED_SITES_18):
            uncovered.append(f'{name} -> {url}')
    if uncovered:
        issues.append('25 行表域名未被 18 站覆盖: ' + '; '.join(uncovered))
    for flag in ('PHONE_REQUIRED', 'EMAIL_OPTIONAL', 'DEDUP_COMPANY_ONE_ROW',
                 'DEDUP_AGAINST_DELIVERED', 'REQUIRE_NEW_SOURCE',
                 'PREFER_REAL_BUSINESS', 'DELIVER_AS_EXCEL'):
        if not globals().get(flag):
            issues.append(f'口径常量被关: {flag}')
    return (not issues), issues


if __name__ == '__main__':
    ok, issues = audit()
    print(f'规则自检: {"全绿" if ok else "有问题"}')
    for i in issues:
        print('  -', i)
    print(f'8 条原话 / {len(BANNED_SITES_18)} 禁源站 / {len(SITE_TABLE_25)} 行禁站表 / 7 项口径常量')
    print('命名示例:', delivery_name(10000, '2026-12-02'))
