# -*- coding: utf-8 -*-
"""
ban_rules.py — 禁雷规则统一收集器（每日增量任务用）

原理: 用 AST 扫描项目里所有历史排雷脚本的顶层 re.compile(...) 赋值,
自动收集全部「禁雷正则」; 变量名含 WHITELIST/KEEP/RESTORE 的视为「误报保护」例外。
规则作用域: 变量名含 CAT_BAN 的只作用于「類別」字段(与原脚本一致), 其余作用于 公司名/邮箱/链接。
另外移植 r14 的 URL slug 分词规则(TOKEN_EXACT/TOKEN_PREFIX)与 HotFrog 禁分类尾段。
以后任何排雷脚本新增规则, 本模块自动生效, 无需改动。

用法:
    from ban_rules import is_mine, RULE_COUNT
    reason = is_mine(name, email, link, cat='')   # 返回 None=干净, 否则返回 (规则名, 命中描述)
"""
import ast
import os
import re
import sys
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))

RULE_SOURCES = [
    'mine_sweep_final.py',      # R5 五维深扫
    'remove_mines_r5.py',       # R5 修复
    'remove_mines_r6.py',       # R6 修复
    'mine_sweep_r7.py',         # R7 简体/英文边缘词
    'mine_sweep_r7b.py',        # R7B 保险巨头/体育/名录
    'mine_sweep_r8.py',         # R8 脏名
    'mine_sweep_r9.py',         # R9 隐形字符/粘连/药品
    'mine_sweep_r10.py',        # R10 污染邮箱/巨头
    'mine_sweep_r11.py',        # R11 邮箱语法/政府特征
    'mine_sweep_r12.py',        # R12 协会/停车场/连锁/法律
    'mine_sweep_r13.py',        # R13 宽词变体(club/宗教/调解)
    'mine_sweep_r14.py',        # R14 URL slug/分类
]

EXC_TOKENS = ('WHITELIST', 'KEEP', 'RESTORE')   # 变量名含这些 = 误报保护例外
# 校验器类正则(源脚本里用于「不匹配才报问题」的语法校验, 非禁雷规则, 语义相反不可收):
VALIDITY_SKIP = {
    'mine_sweep_r11.py:MAIL_RE',    # 邮箱语法有效正则: 收进来等于「邮箱格式合法=雷」
    'mine_sweep_r11.py:PHONE_RE',   # 电话格式有效正则: 同上
}
# 字段作用域: 源脚本里这些规则只查特定字段, 合并时丢失了范围, 在此恢复。
# (查错字段会误伤: 如 PHONE_IN_NAME 是抓「公司名里塞电话」的垃圾listing,
#  而香港商家邮箱 local part 带自家电话数字是常见好习惯 wpk25171920@gmail.com)
FIELD_SCOPE = {
    'mine_sweep_r9.py:PHONE_IN_NAME': ('name',),
    'mine_sweep_r9.py:JS_DOMAIN':     ('link',),   # JS库域名: 只查来源链接
    'mine_sweep_final.py:NAME_WIDE':  ('name',),
    'remove_mines_r5.py:R5_MED':      ('name',),   # 品牌邮箱域名(dermatriz.com)非医疗证据
    'mine_sweep_r12.py:ASSOC_NAME':   ('name',),
    'mine_sweep_r12.py:CHAIN':        ('name',),
    'mine_sweep_r7b.py:R7B':          ('name',),
    'mine_sweep_r7.py:R7_EN':         ('name',),
    # 2026-11-24 补盲区: 只查名字+来源链接, 邮箱域名不算行业证据
    # (如 abc-association.com 邮箱的普通公司须放行, HR 自检用例)
    'ban_rules.py:HR_GAP_20261124':   ('name', 'link'),
    # 2026-11-26 补盲区: 校名/上市公司名只看名字+来源链接, 邮箱域名不算证据
    'ban_rules.py:SCHOOL_20261126':   ('name', 'link'),
    'ban_rules.py:LISTED_20261126':   ('name', 'link'),
}
# 命中排除: 源脚本里的人工判定误报(合并时丢失), 命中文本匹配此正则则放行
RULE_HIT_EXCLUDE = {
    'mine_sweep_final.py:GOV_WIDE': re.compile(r'(?i)^(court|ofca)$'),  # court=屋苑名, ofca=URL base64 子串
}
CAT_SCOPE_TOKEN = 'CAT_BAN'                      # 变量名含这个 = 只查類別字段

# HotFrog URL 官方分类尾段禁项(R14 判定; 2026-11-20 补 legal-services——
# slug 无法律词 + 分类尾段 legal-services 的法律公司此前会漏)
BANNED_URL_CATS = {
    'medical-treatments', 'eye-care', 'skin-care', 'spa-services',
    'banks-financial-services', 'business-financial-services',
    'training-programs', 'business-organizations',
    'legal-services',
}
# 2026-11-26 盲审补漏: HotFrog 分类尾段子串匹配(截断免疫)。
# 库内链接尾段存在截断(immigrati/attorne), 精确匹配失效; 子串对
# /company/ 之后的路径整体检查。UUID 链接(Overture/OSM)为纯十六进制,
# 不可能含这些子串, 无误伤面。
BANNED_URL_SUBSTR = (
    'attorne',          # attorneys / intellectual-property-attorne(截断)
    'legal-service',    # specialized-legal-services 等
    'immigrat',         # immigration-services / immigrati(截断)
    '-schools',         # specialized-schools / professional-trade-schools
    'associations-clubs',
    'credit-card',      # credit-cards 分类
)

# R10 污染/占位邮箱精确清单(小写精确匹配)
POLLUTED_EMAILS = {
    'georgecao63@163.net', 'a@b.c', 'enquiry@aim.hk', 'enquiry@abchk.com',
    'renigade@mediaone.net', 'donate@opencart.com', 'enquiry@company.com.hk',
    'inquiry@cash.com.hk', 'tgyhr@sohu.com', 'lkas60@yahoo.com.hk',
    'dddaas758@yahoo.com.hk', 'meandy02@yahoo.com.hk', 'yuworkshop@gmail.com',
    'kjfdfe@yahoo.com.hk', 'l@r.a', 'if@qmad.ritem.a',
}


def _const_strs(node):
    out = []
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        out.append(node.value)
    elif isinstance(node, (ast.Set, ast.List, ast.Tuple)):
        for el in node.elts:
            out.extend(_const_strs(el))
    return out


def collect():
    bans, keeps, tokens_exact, tokens_prefix = {}, {}, set(), ()
    for fn in RULE_SOURCES:
        p = os.path.join(BASE, fn)
        if not os.path.exists(p):
            continue
        src = open(p, encoding='utf-8').read()
        tree = ast.parse(src, filename=fn)
        # 第一遍: 收集顶层简单字面量(字符串/列表/集合/元组), 供 re.compile eval 使用
        env = {'re': re}
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                nm = node.targets[0].id
                vals = _const_strs(node.value)
                if vals and len(vals) == sum(1 for _ in vals):
                    try:
                        env[nm] = eval(ast.get_source_segment(src, node.value), {'re': re})
                    except Exception:
                        pass
        # 第二遍: 收集 re.compile 规则
        for node in tree.body:
            if not isinstance(node, ast.Assign) or len(node.targets) != 1:
                continue
            t = node.targets[0]
            if not isinstance(t, ast.Name):
                continue
            name = t.id
            if (isinstance(node.value, ast.Call)
                    and isinstance(node.value.func, ast.Attribute)
                    and node.value.func.attr == 'compile'):
                seg = ast.get_source_segment(src, node.value)
                if not seg:
                    continue
                try:
                    rex = eval(seg, dict(env))
                except Exception as e:
                    print(f'[ban_rules] 跳过 {fn}:{name}: {e}', file=sys.stderr)
                    continue
                if f'{fn}:{name}' in VALIDITY_SKIP:
                    continue   # 校验器正则, 语义与禁雷相反, 不收
                if any(k in name.upper() for k in EXC_TOKENS):
                    keeps[f'{fn}:{name}'] = rex
                else:
                    bans[f'{fn}:{name}'] = rex
            elif name == 'TOKEN_EXACT':
                tokens_exact |= set(_const_strs(node.value))
            elif name == 'TOKEN_PREFIX':
                tokens_prefix = tuple(_const_strs(node.value))
    return bans, keeps, tokens_exact, tokens_prefix


BANS, KEEPS, TOKEN_EXACT, TOKEN_PREFIX = collect()
RULE_COUNT = len(BANS)
KEEP_COUNT = len(KEEPS)

# 合并器补遗: 源脚本只收了简体医疗词(R7_SIMP 医院|诊所...), 繁体没人管 — 自检发现的真盲区
BANS['ban_rules.py:EXTRA_TRAD_MED'] = re.compile(
    r'醫院|醫務|診所|西醫|中醫|藥房|藥廠|藥行|藥業|\bhospital\b', re.I)
RULE_COUNT = len(BANS)

# 2026-11-24 交付核查发现的盲区: 62,124 存量独立关键词扫出 2,429 条禁行业漏网 —
# Overture/TA/Kompass 等源的英文名 + 繁体名没被既有规则盖住(醫療/牙科/獸醫/Dental/
# Education/School/College/Kindergarten/Investment/Bank/Insurance/Securities/
# Exchange/Capital/Church/停車場/Secretarial/Government...)。
# 覆盖 HR 禁项: 医疗/法律/教育/協會/宗教/停车场/金融/连锁/秘书公司/政府。
# 词边界防误伤: bank/school/college/exchange/parking 用 \b; Churchouse/
# Church's 炸鸡/Louboutin 等由 KEEPS 既有保护兜底。
BANS['ban_rules.py:HR_GAP_20261124'] = re.compile(
    r'醫療|医疗|牙科|獸醫|兽医|醫學|医学|脊醫|dental|clinic|pharmacy|'
    r'medical|healthcare|physio|'
    r'law\s*-?\s*firm|solicitor|barrister|律師|律师|大律師|'
    r'\bschool\b|學校|学校|education|補習|补习|tutorial|幼稚園|kindergarten|'
    r'\bcollege\b|學院|学院|institute\s+of|'
    r'協會|协会|association\b|商會|商会|工會|工会|聯會|联会|總會|总会|'
    r'教會|教会|\bchurch\b|寺廟|temple\b|佛堂|教堂|福音|宣道會|浸信會|'
    r'停車場|停车场|\bparking\b|car\s*park|'
    r'銀行|银行|\bbank\b|保險|保险|insurance\b|證券|证券|securities\b|'
    r'投資|投资|investment|財務|财务|finance\b|貸款|贷款|\bloan\b|'
    r'找換|找换|\bexchange\b|forex|\bcapital\b|'
    r'7-?Eleven|麥當勞|麦当劳|McDonald|KFC\b|星巴克|Starbucks|'
    r'Circle\s*K\b|OK便利店|吉野家|'
    r'secretarial|公司註冊|公司注册|company\s*registration|'
    r'government\b|hksar|政府', re.I)
RULE_COUNT = len(BANS)

# 2026-11-24 三轮核查补漏: R12 的 CHAIN 名单盖不住这些港式连锁(存量 51 条漏网):
# 大家乐/Delifrance/元気寿司/Jollibee/Maxim's Caterers。只收确定品牌全称,
# 不收 元氣堂/元氣一杯 等非寿司同字词。
BANS['ban_rules.py:CHAIN_20261124'] = re.compile(
    r"cafe\s*['\s]?d[eé]\s*coral|大家樂|大家乐|delifrance|"
    r"genki\s*sushi|元氣壽司|元气寿司|元気寿司|"
    r"jollibee|maxim'?s\s*caterer|yoshinoya", re.I)
RULE_COUNT = len(BANS)

# 占位符名(test/demo/nil 等)不配做公司数据
BANS['ban_rules.py:PLACEHOLDER_20261124'] = re.compile(
    r"^\s*(test|testing|demo|sample|n/?a\b|nil|unknown|xxx+)\s*$", re.I)
RULE_COUNT = len(BANS)

# 2026-11-26 交付复核补漏(上司点名学校漏网): HR_GAP 有 學校/教育/幼稚園/\bschool\b,
# 但 小學/中學/書院/學堂/幼兒園/nursery/academy/留學 不在其中 → 「賽馬會毅小學」类校名全漏。
# 只收强校名字词, 不收「校」单字(误伤 校服厂/校区服务商)。
BANS['ban_rules.py:SCHOOL_20261126'] = re.compile(
    r'小學|小学|中學|中学|書院|书院|學堂|学堂|幼兒園|幼儿园|'
    r'幼稚園|kindergarten|\bnursery\b|pre-?school|\bacademy\b|'
    r'留學|留学|升學|升学|夜中學|夜中学', re.I)
RULE_COUNT = len(BANS)

# 2026-11-26 上市公司补漏(上司清单新增项): 此前零覆盖(騰訊控股/東方海外全裸奔)。
# 只收知名上市企业及集团专名(去歧义全称/惯用简称), 不收 集團/控股 单字泛词。
BANS['ban_rules.py:LISTED_20261126'] = re.compile(
    r'匯豐|汇丰|滙豐|HSBC|恒生銀行|恒生银行|Hang\s*Seng|中銀香港|中银香港|'
    r'BOC(HK| Hong Kong)|渣打|Standard\s*Chartered|東亞銀行|东亚银行|BEA\b|'
    r'騰訊|腾讯|Tencent|阿里巴巴|Alibaba|美團|美团|Meituan|'
    r'新鴻基地產|新鸿基地产|Sun\s*Hung\s*Kai|長江實業|长江实业|長江和記|长江和记|'
    r'CK\s*Hutchison|和記黃埔|和记黄埔|恒基兆業|恒基兆业|Henderson|'
    r'新世界發展|新世界发展|New\s*World\s*Dev|太古股份|太古集團|太古集团|Swire|'
    r'怡和|Jardine|置地|Hongkong\s*Land|領展|领展|Link\s*REIT|'
    r'港鐵公司|港铁公司|MTR\b|九龍倉|九龙仓|Wharf|'
    r'華潤|华润|China\s*Resources|招商局|China\s*Merchants|'
    r'中電控股|中电控股|CLP\b|香港中華煤氣|香港中华煤气|Towngas|'
    r'國泰航空|国泰航空|Cathay\b|友邦保險|友邦保险|AIA\b|保誠|保诚|Prudential|'
    r'匯創控股|汇创控股|李錦記|李锦记|Lee\s*Kum\s*Kee|維他奶|维他奶|Vitasoy|'
    r'旺旺|Want\s*Want|恒安|Hengan|周大福|Chow\s*Tai\s*Fook|'
    r'莎莎國際|莎莎国际|Sa\s*Sa|卓悅|卓悦|Bonjour|利豐|利丰|Li\s*(&|and)\s*Fung|'
    r'信和置業|信和置业|Sino\s*Land|恒隆|Hang\s*Lung|希慎興業|希慎兴业|Hysan|'
    r'中石化|Sinopec|中石油|PetroChina|中國移動|中国移动|China\s*Mobile|'
    r'中國聯通|中国联通|中國電信|中国电信|小米|Xiaomi|比亞迪|比亚迪|BYD\b', re.I)
RULE_COUNT = len(BANS)

# ---------------------------------------------------------------------------
# 2026-11-26 盲审补漏第二轮(上司清单全行业独立关键词盲审揪出的残余漏网)。
# 上一轮 SCHOOL/LISTED 只盖了部分词, 本轮按行业补齐。FIELD_SCOPE 全部只查
# 公司名字段: 链接 slug 里的子串(7-11/sehk/court/house)误伤太多, 一律不查。
# ---------------------------------------------------------------------------
FIELD_SCOPE['ban_rules.py:MED_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:MED_GAP_20261126B'] = re.compile(
    r'診療|诊疗|診所|诊所|牙醫|牙医|牙科|獸醫|兽医|televet|\bvets?\b|'
    r'中醫|中医|藥業|药业|藥房|药房|涼茶|凉茶|護養院|护养院|護老院|护老院|'
    r'安老院|醫學|医学|驗身|体检中心|health\s*check|'
    r'東華三院|东华三院|保良局|嗇色園|啬色园|東蓮覺苑|'
    r'hospitals?(?!ity)|clinic|medicare|腫瘤|肿瘤|癌症|癌\s*中心|'
    r'跌打|醫館|醫舘|医馆|正骨|整脊|理療|理疗|痛症|'
    r'耳鼻喉|精神科|心臟|心脏|眼科|皮膚科|皮肤科|骨科|婦產|妇产|兒科|儿科|'
    r'泌尿|植牙|矯齒|矫齿|洗牙|牙齒|牙齿|'
    r'視光|视光|驗眼|验眼|optometric|營養師|营养师|nutritionist|'
    r'治療|治疗|(?<!aroma)therap|護理院|护理院|nursing\s*home|醫藥|医药', re.I)
FIELD_SCOPE['ban_rules.py:LAW_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:LAW_GAP_20261126B'] = re.compile(
    r'律師|律师|法律|大律師|清盤|清盘|破產|破产|移民|'
    r'\blawyers?\b|\battorneys?\b|\bsolicitors?\b|\bbarristers?\b|'
    r'\blegal\b|law\s*firms?\b|notary|公證|公证', re.I)
FIELD_SCOPE['ban_rules.py:EDU_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:EDU_GAP_20261126B'] = re.compile(
    r'學校|学校|學院|学院|書院|书院|大學|大学|教學|教学|學習|学习|'
    r'培訓|培训|補習|补习|教育|進修|进修|幼兒|幼儿|夜校|'
    r'school|college|academy|university|universiti|education|'
    r'learning|montessori|'
    r'tutoring|\btutor\b|\bHKU\b|'
    r'教育中心|課程|课程|學會考|会考|dse\b|'
    r'play\s*group|playgroup|pre-?school|preschool|pre-?nursery', re.I)
FIELD_SCOPE['ban_rules.py:ASSOC_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:ASSOC_GAP_20261126B'] = re.compile(
    r'協會|协会|聯盟|联盟|聯誼|联谊|基金會|基金会|慈善|互助社|'
    r'總會|总会|校友|alumni|福群會|福群会|群益會|群益会|義工|义工|'
    r'charity|foundation|association|humanitarian|救援|'
    r'賽馬會|赛马会|jockey\s*club|扶輪社|扶轮社|獅子會|狮子会|'
    r'青少年服務|青少年服务|青年幹線|青年干线|綜合服務中心|综合服务中心|'
    r'長者地區中心|长者地区中心|社會服務中心|社会服务中心|'
    r'長者|长者|老人院|elderly|安老|護老|护老|'
    r'工會|工会|職工會|职工会|婦聯|妇联|'
    r'社企|social\s*enterprise|\bNGO\b|'
    r'救世軍|救世军|salvation\s*army|紅十字會|红十字会|red\s*cross|'
    r'ymca\b|ywca\b|童軍|童军|scouts?\b|女童軍|女童军|'
    r'仁愛堂|仁爱堂|博愛醫院|博爱医院|樂施會|乐施会|oxfam|'
    r'無國界|无国界|unicef|wwf|宣明會|宣明会|world\s*vision|'
    r'家庭福利|家庭服務|家庭服务|社區服務|社区服务|社會服務|社会服务|'
    r'鄰舍中心|邻舍中心|綜合家庭|综合家庭|康健中心|康健中心|'
    r'聖約翰|圣约翰|st\.?\s*john', re.I)
FIELD_SCOPE['ban_rules.py:REL_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:REL_GAP_20261126B'] = re.compile(
    r'教會|教会|教堂|佛教|基督教|天主教|禪|禅|靈糧堂|灵粮堂|'
    r'長老會|长老会|浸信會|浸信会|宣道會|宣道会|循道衛理|循道卫理|'
    r'道觀|道观|精舍|禱告|祷告|彌撒|弥撒|福音|'
    r'agcchurch|templegate|'
    r'祈禱|祈祷|prayer|wesleyan|caritas|明愛|明爱|canossian|'
    r'retreat\s*(house|centre|center)|world\s*mission|pastoral|'
    r'五旬節|五旬节|聖潔會|圣洁会|佈道所|布道所|佈道會|布道会|'
    r'佈道|布道|傳道|传道|團契|团契|(?<!taichi)fellowship|差會|差会|'
    r'神學院|神学院|seminary|修會|修会|靜修|静修|仙館|仙馆|仙壇|仙坛|'
    r'\bchurch(es)?\b|\bchapel\b|monastery|\btemple\b|\bparish\b', re.I)
FIELD_SCOPE['ban_rules.py:PARK_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:PARK_GAP_20261126B'] = re.compile(
    r'停車場|停车场|泊車|泊车|car\s*park|parking', re.I)
FIELD_SCOPE['ban_rules.py:FIN_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:FIN_GAP_20261126B'] = re.compile(
    r'credit|期貨|期货|證券|证券|保險|保险|信貸|信贷|貸款|贷款|'
    r'按揭|外匯|外汇|找換|找换|loan|financ|銀行|银行|\bbank\b|'
    r'當鋪|当铺|押店|大押|'
    r'welend|\blend(ing|ers?)\b|財華|财华|債務重組|债务重组|'
    r'axa(?!\s*southside)|aialuckyjumbo', re.I)
FIELD_SCOPE['ban_rules.py:CHAIN_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:CHAIN_GAP_20261126B'] = re.compile(
    r'h&\s?m\b|uniqlo|zara|watsons|genki|7-?eleven|\b7-11\b|'
    r'麥當勞|麦当劳|mcdonald|starbucks|星巴克|kfc\b|肯德基|'
    r'\bsubway\b|大家樂|大家乐|大快活|美心|譚仔|谭仔|'
    r'吉野家|海底撈|海底捞|必勝客|必胜客|pizza\s*hut|屈臣氏|'
    r'百佳(ParknShop|超級市場|超级市场)|惠康|wellcome|mannings|萬寧|万宁|'
    r'hktvmall|优衣库|優衣庫|'
    r'阿信屋|a\s*sin\s*house|759\s*store|'
    r'outback|ruth\'?s\s+chris|spaghetti\s*house|意粉屋|'
    r'coco\s*壱?番?屋|壱番屋|ichibanya|\bqb\s*house\b|etude\s*house|'
    r'the\s+chop\s+house|miki\s+house|hkexcel|'
    r'759|mikimoto', re.I)
FIELD_SCOPE['ban_rules.py:CORPSVC_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:CORPSVC_GAP_20261126B'] = re.compile(
    r'會計師|会计师|會計|会计|會計事務所|会计事务所|審計|审计|稅務|税务|'
    r'\bcpa\b|c\.p\.a|accountan|'
    r'corporate\s*services|企業服務|企业服务|秘書|秘书|'
    r'公司註冊|公司注册|company\s*registration|secretaria|'
    r'執業會計|执业会计|稅務師|税务师|taxation|tax\s*consult', re.I)
FIELD_SCOPE['ban_rules.py:GOV_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:GOV_GAP_20261126B'] = re.compile(
    # 2026-12-01 人工评审修正: 「政府/消防」加负向断言——政府認證/政府認可/消防工程/
    # 消防設備 是民间实业的产品认证与工程描述(柏盈木業政府認證防火門/張文消防工程顧問),
    # 非政府机构; 真政府词(政府部門/政府機關/消防處/消防局)仍拦。既定语义"消防工程≠消防处"。
    r'政府(?!認證|认证|認可|认可|註冊|注册|核準|核准)|'
    r'立法會|立法会|議員|议员|警署|警察|消防(?!工程|設備|设备|器材|裝置|装置|系統|系统|閥|阀|門|门|顧問|顾问)|海關|海关|'
    r'入境事務|入境事务|稅局|税局|郵局|邮局|郵政|邮政|廉政|'
    r'裁判法院|終審法院|终审法院|高等法院|區域法院|区域法院|'
    r'家事法庭|紀律部隊|纪律部队|magistracy|管理處|管理处|'
    r'民政事務|民政事务|公營|公营|投考|'
    r'court\s+of\s+(final\s+appeal|arbitration)|family\s+court|'
    r'district\s+court|high\s+court|'
    r'茶具文物館|茶具文物馆|flagstaff\s*house|fwd\s*house|富衛|富卫|'
    r'公共圖書館|公共图书馆|public\s+library|游泳池|太空館|太空馆|'
    r'香港科學館|香港科学馆|香港歷史博物館|香港历史博物馆|'
    r'配水庫|配水库|濕地公園|湿地公园|地質博物館|地质博物馆|'
    r'領事館|领事馆|領事|领事|consulate|'
    r'港鐵|港铁|城巴|新巴|九巴|電車站|电车站|電車廠|电车厂|輕鐵站|轻铁站', re.I)
FIELD_SCOPE['ban_rules.py:LISTED_B_20261126B'] = ('name',)
BANS['ban_rules.py:LISTED_B_20261126B'] = re.compile(
    r'控股有限公司|控股有限責任|新鴻基|新鸿基|達芙妮|达芙妮|'
    r'Daphne\s*International|載通|载通|Kowloon\s*Motor\s*Bus|'
    r'華融國際|华融国际|健活通|港豐貿易|港丰贸易|美高控股|臻譽控股|臻誉控股|'
    r'宇田控股', re.I)
FIELD_SCOPE['ban_rules.py:SRC_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:SRC_GAP_20261126B'] = re.compile(
    r'黃頁|黄页|廠商會|厂商會|廠商会|厂商会|貿發局|贸发局|'
    r'openrice|開飯|开饭|hktdc|tdctrade|yellowpages', re.I)
# 邮箱域名铁证: .org.hk 香港域名注册局只发给非牟利机构(協會/慈善/宗教/社企/工会),
# .edu.hk 学校, .gov.hk 政府, hku/ust/cuhk 等为大学域名。全部属上司禁行业/机构类。
EMAIL_DOMAIN_BAN_RE = re.compile(
    r'@(?:[a-z0-9_-]+\.)+(?:org|edu|gov)\.hk'
    r'|@(?:hku|ust|cuhk|hkbu|cityu|polyu|eduhk|hkust|vtc)\.hk', re.I)
# 邮箱线索雷: 邮箱本体带机构标识(playgroup 游戏班/ymca·ywca 女青·青会/axa 保险代理域)
EMAIL_HINT_BAN_RE = re.compile(
    r'play\s*group|playgroup|ymca|ywca|\.axa\.|@axa\.com', re.I)
FIELD_SCOPE['ban_rules.py:EMAIL_DOMAIN_20261126B'] = ('email',)
BANS['ban_rules.py:EMAIL_DOMAIN_20261126B'] = re.compile(
    EMAIL_DOMAIN_BAN_RE.pattern + '|' + EMAIL_HINT_BAN_RE.pattern, re.I)
RULE_COUNT = len(BANS)

# 2026-12-01 半价结算复盘: 上司口径"很多行业"未提供名单, 按敏感原则扩面到清单外的
# 行业大类(地产/补习/会计/殡葬/传媒/交通/医药/宗教等)。只查 name, 后缀 _20261201
# 走 KEEP 前置段(防白名单放行, 同 20261126 系)。负向断言挡已确认误报:
# 消防工程≠政府消防处 / 宜家僱傭≠IKEA / 百佳清潔≠百佳超市 / 巴士公司≠公交站设施。
BANS['ban_rules.py:PROPERTY_20261201'] = re.compile(
    r'地產|地产|物業|物业|置業|置业|寫字樓|写字楼|商廈|商厦|屋苑|樓宇買賣|樓宇租|房屋中介|租賃|租务')
FIELD_SCOPE['ban_rules.py:PROPERTY_20261201'] = ('name',)
BANS['ban_rules.py:EDU2_20261201'] = re.compile(
    r'補習|补习|幼稚園|幼稚园|幼兒園|幼儿园|托兒|托儿|培訓|培训|教育|導師|导师|音樂學院|音乐学院|学院|大學|大学|學校|学校|書院|书院')
# 2026-12-01 人工评审修正: 删「琴行」——琴行=乐器零售实业(青苗/通利/八音), 非补习学校;
# 「音樂學院」(教育)仍拦。上司要求"最好实业", 乐器零售属实业, 误杀放行。
FIELD_SCOPE['ban_rules.py:EDU2_20261201'] = ('name',)
BANS['ban_rules.py:FIN2_20261201'] = re.compile(
    r'會計師|会计师|會計|会计|審計|审计|核數|核数|税務|税务|稅務|投资|投資|理財|理财|信貸|信贷|按揭|基金的|資產管理|资产管理|典當|典当|大押|押|放款|財務公司|财务公司|證券|证券|保險|保险|銀行|银行')
FIELD_SCOPE['ban_rules.py:FIN2_20261201'] = ('name',)
BANS['ban_rules.py:ASSOC2_20261201'] = re.compile(
    r'協會|协会|商會|商会|工會|工会|基金會|基金会|聯誼|联谊|同學會|同学会|校友會|校友会|總會|总会|聯合會|联合会|促進會|促进会|慈善|義工|义工|善堂|發展促進')
FIELD_SCOPE['ban_rules.py:ASSOC2_20261201'] = ('name',)
BANS['ban_rules.py:REL2_20261201'] = re.compile(
    r'教會|教会|教堂|寺廟|寺庙|道觀|道观|佛堂|佛教|道教|基督教|天主教|回教|清真|神廟|神庙|修道院|佈道|布道|團契|团契|善堂')
FIELD_SCOPE['ban_rules.py:REL2_20261201'] = ('name',)
BANS['ban_rules.py:FUNERAL_20261201'] = re.compile(
    r'殯儀|殡仪|殯葬|殡葬|墳場|坟场|墓園|墓园|骨灰|靈堂|灵堂|紙紮|纸扎|壽衣|寿衣|funeral|cemetery')
FIELD_SCOPE['ban_rules.py:FUNERAL_20261201'] = ('name',)
BANS['ban_rules.py:MEDIA2_20261201'] = re.compile(
    r'報社|报社|電視台|电视台|電台|电台|傳媒|传媒|新聞|新闻|出版社|杂志|雜誌|日報|日报|晚報|晚报')
FIELD_SCOPE['ban_rules.py:MEDIA2_20261201'] = ('name',)
BANS['ban_rules.py:TRANSIT2_20261201'] = re.compile(
    r'巴士公司|巴士有限公司|的士(?!高)|鐵路|铁路|港鐵|港铁|九巴|城巴|新巴|電車|电车|渡輪|渡轮|航空公司|船公司|機場|机场|停車場|停车场|泊車|泊车')
FIELD_SCOPE['ban_rules.py:TRANSIT2_20261201'] = ('name',)
BANS['ban_rules.py:PHARMA2_20261201'] = re.compile(
    r'醫藥|医药|藥業|药业|藥房|药房|藥行|药行|診所|诊所|牙醫|牙医|中醫|中医|西醫|西医|物理治療|物理治疗|護理院|护理院|安老院|獸醫|兽医|體檢|体检|健康中心|排毒|减肥|減肥|瘦身|豐胸|丰胸|整形')
FIELD_SCOPE['ban_rules.py:PHARMA2_20261201'] = ('name',)
BANS['ban_rules.py:CHAIN2_20261201'] = re.compile(
    r'便利店|萬寧|万宁|屈臣氏|惠康|百佳(?!清潔|清洁)|AEON|IKEA(?!僱傭|雇佣)|宜家(?!僱傭|雇佣)|麦当劳|麥當勞|肯德基|KFC|星巴克|STARBUCKS|優衣庫|优衣库|UNIQLO|无印|無印|MUJI|必勝客|必胜客|達美樂|达美乐|漢堡王|汉堡王')
FIELD_SCOPE['ban_rules.py:CHAIN2_20261201'] = ('name',)
BANS['ban_rules.py:GOV2_20261201'] = re.compile(
    # 2026-12-01 人工评审: 政府(認證/認可/註冊)是民间厂商产品资质描述(柏盈木業政府認證防火門),
    # 非政府机构, 负向断言放行; 真政府词(政府部門/機關)仍拦。GOV2 属前置段, 必须自身处理。
    r'管理處|管理处|政府(?!認證|认证|認可|认可|註冊|注册|核準|核准)|民政|警署|警察|消防處|消防局|入境處|入境事务|稅務局|税务局|海事處|海事署|海關|海关|立法會|立法会|議員|议员|區議會|区议会|政務|政务|委員會|委员会|管理局')
FIELD_SCOPE['ban_rules.py:GOV2_20261201'] = ('name',)
BANS['ban_rules.py:LAW2_20261201'] = re.compile(
    r'律師|律师|大律師|大律师|法律|法庭|法院|公證|公证|仲裁|訴訟|诉讼|司法|法務|法务|立案法團|立案法团')
FIELD_SCOPE['ban_rules.py:LAW2_20261201'] = ('name',)

# 2026-12-01 上司原话第2条落地: 同名多号审计揪出的连锁分店品牌(19个全漏网)。
# 连锁店属上司明令禁项, CHAIN 既有名单未盖全。只收这些确认的连锁零售/餐饮品牌全称,
# 用词边界防子串误伤; FIELD_SCOPE 只查 name(_20261201 后缀走 KEEP 前置)。
BANS['ban_rules.py:CHAIN_BRANDS_20261201'] = re.compile(
    r"watson['\u2019]?s\s+wine|oliver'?s?\s+super\s*sandwich|fotomax|"
    r"marks\s*[&\s]+\s*spencer|mark\s+and\s+spencer|brooks\s+brothers|"
    r"agn[eè]s\s*b\b|parsons\s*music|jumpin'?\s*gym|staccato|sk-?ii\b|"
    r"chow\s*sang\s*sang|pandora\b|timberland\b|lens\s*crafters|"
    r"dr\.?\s*martens|sushiro|victorinox\b", re.I)
FIELD_SCOPE['ban_rules.py:CHAIN_BRANDS_20261201'] = ('name',)

# 2026-12-02 人工评审补漏: 地产代理品牌名不含"地產/物業" keyword, PROPERTY 规则靠关键词拦不住。
# 上司明令禁地产, 利嘉阁(Ricacorp)/中原/美联/香港置业等品牌名本身即雷。只收确认的大型地产代理
# 品牌全称, 用词边界; "美聯電單車服務"这类含"美聯"但非地产的实业不放行 -> 用精确品牌组合词,
# 不用裸"美聯"。走 _20261201 后缀 => pre-KEEP 段, 白名单护不住。
BANS['ban_rules.py:PROPERTY_BRANDS_20261201'] = re.compile(
    # 利嘉阁: 独立商号 / 后跟物业地产/Property/分行/国际 等代理语境才拦;
    # "利嘉閣家居設計"这类含字但非地产的实业放行(负向断言)。
    r'利嘉閣(?!家居|設計|设计|裝修|装修|工程|建材)|利嘉阁(?!家居|设计|装修|工程|建材)|'
    r'ricacorp|中原地產|中原地产|centaline|'
    r'美聯地產|美联地产|美聯物業|美联物业|midland\s+(?:realty|property|holding)|'
    r'香港置業|香港置业|hong\s*kong\s*property\s*agency|'
    r'太古地產|太古地产|swire\s*properties|新鴻基地產|新鸿基地产|sun\s*hung\s*kai\s*properties',
    re.I)
FIELD_SCOPE['ban_rules.py:PROPERTY_BRANDS_20261201'] = ('name',)
RULE_COUNT = len(BANS)

# R13 教训补漏: R12 的 carpark 正则盖不住 Parking 单词(Hk City Parking 漏删), slug 精确词补上
TOKEN_EXACT = TOKEN_EXACT | {'parking'}

# HR 禁源站点(2026-11-20 正式清单 18 站): 來源鏈接域名命中即雷, 高于 KEEP(来源是客观证据)
# 覆盖: 政府註冊名冊(屋宇署/機電署) / 商會會員名錄(FSICA/HKFEMC/總商會/廠商會) / 政府回收名錄 /
#       政府開放數據+牌照名冊(data.gov.hk 系) / 中小企平台 / 公開商家資料(Google Maps/黃頁/名录/OpenRice/Yelo/HKTDC/工貿署)
SOURCE_BAN_DOMAINS = {
    'bd.gov.hk', 'emsd.gov.hk', 'fsica.org.hk', 'hkfemc.org',
    'wastereduction.gov.hk', 'data.gov.hk', 'hksme.hk', 'sb.gov.hk',
    'yp.com.hk', 'mingluji.com', 'openrice.com', 'openrice.com.hk', 'yelo.hk',
    'hktb.com', 'hktdc.com', 'tid.gov.hk', 'chamber.org.hk', 'cma.org.hk',
}


def _banned_source(link):
    """HR 禁源 18 站: 來源鏈接域名命中返回 ('禁源', 域名); google.com 仅封 /maps 路径"""
    if not link:
        return None
    try:
        net = (urlparse(link).netloc or '').lower()
    except Exception:
        return None
    net = net[4:] if net.startswith('www.') else net
    if not net:
        return None
    if net.endswith('google.com') and '/maps' in link.lower():
        return ('禁源', 'google.com/maps')
    for d in SOURCE_BAN_DOMAINS:
        if net == d or net.endswith('.' + d):
            return ('禁源', d)
    return None


def _hit(rex, text):
    if not text:
        return None
    m = rex.search(text)
    return m.group(0)[:40] if m else None


def _banned_cat(link):
    """官方分类尾段禁项(优先级高于 KEEP: 商号不会自我归到禁分类)。
    2026-11-26 补: 库内链接尾段存在截断(immigrati/attorne), 精确匹配失效,
    增加子串匹配 BANNED_URL_SUBSTR, 对 /company/ 之后的路径段整体检查。"""
    if not link:
        return None
    parts = [x for x in link.rstrip('/').split('/') if x]
    if 'company' in parts:
        idx = parts.index('company')
        if len(parts) >= idx + 4 and parts[-1] in BANNED_URL_CATS:
            return ('URL分类', parts[-1])
        rest = '/'.join(parts[idx + 2:])
        for tok in BANNED_URL_SUBSTR:
            if tok in rest:
                return ('URL分类', tok)
    return None


def _url_checks(link):
    """R14 移植: company 后所有段分词 + 分类尾段"""
    if not link:
        return None
    parts = [x for x in link.rstrip('/').split('/') if x]
    if 'company' in parts:
        idx = parts.index('company')
        # slug: company 后的每一段(短链只有 base64 id 段, 分词后不会命中 token)
        for seg in parts[idx + 1:]:
            for tok in seg.lower().split('-'):
                if tok in TOKEN_EXACT:
                    return (f'slug:{tok}', tok)
                for pf in TOKEN_PREFIX:
                    if tok.startswith(pf):
                        return (f'slug:{pf}*', tok)
        # 分类尾段: /company/<id>/<slug>/<district>/<category>
        r = _banned_cat(link)
        if r:
            return r
    return None


def is_mine(name, email='', link='', cat=''):
    """返回 None=干净; 否则返回 (规则名, 命中描述)"""
    name = (name or '').strip()
    # 污染/占位邮箱精确匹配(最优先: 名字再干净, 邮箱是错位证据就是雷)
    if (email or '').strip().lower() in POLLUTED_EMAILS:
        return ('污染邮箱', email.strip().lower())
    # 官方分类尾段禁项(次优先, 高于 KEEP: 商号不会自我归到 legal-services 等禁分类)
    r = _banned_cat(link)
    if r:
        return r
    # HR 禁源 18 站(高于 KEEP: 来源域名是客观证据, 与商号名无关)
    r = _banned_source(link)
    if r:
        return r
    # 邮箱域名铁证(高于 KEEP: 域名后缀 .org.hk/.edu.hk/.gov.hk 是注册局发放的
    # 机构身份证明, 白名单护商号名护不住这种客观证据; Truth Cornerstone 这类
    # KEEP 白名单保护名配 org.hk 邮箱的照样是机构)
    if (email or '').strip():
        m = EMAIL_DOMAIN_BAN_RE.search(email) or EMAIL_HINT_BAN_RE.search(email)
        if m:
            return ('ban_rules.py:EMAIL_DOMAIN_20261126B', f'email:{m.group(0)}')
    # 类别字段禁项(高于 KEEP: OSM 等源的类别由站点标注, 与商号名无关,
    # 名字带眼镜/工程等保护词也挡不住类别=医疗/金融/法律的雷)
    for rule_name, rex in BANS.items():
        if CAT_SCOPE_TOKEN in rule_name.split(':')[-1]:
            h = _hit(rex, cat or '')
            if h:
                return (rule_name, f'cat:{h}')
    # 2026-11-26 盲审补漏规则(上司清单全行业): 优先于 KEEPS——旧白名单里
    # 裸词 Space / LA Sp?a 会把 University Of Hong Kong Space / La Salle
    # 这类校名整名放行造成漏网。只查名字段, link 仍走 KEEP 之后的原流程。
    for rule_name, rex in BANS.items():
        tail = rule_name.split(':')[-1]
        if not (tail.endswith('_20261126') or tail.endswith('_20261126B') or tail.endswith('_20261201')):
            continue
        if CAT_SCOPE_TOKEN in tail:
            continue
        h = _hit(rex, name)
        if h:
            ex = RULE_HIT_EXCLUDE.get(rule_name)
            if ex and ex.fullmatch(str(h)):
                continue
            return (rule_name, f'name:{h}')
    # 误报保护优先(slug 分词检查必须排在 KEEP 之后: Bruce Law Stunts 的 slug 含 law)
    for kn, rex in KEEPS.items():
        if rex.search(name):
            return None
    for rule_name, rex in BANS.items():
        if CAT_SCOPE_TOKEN in rule_name.split(':')[-1]:
            continue   # 类别规则已在 KEEP 前检查过
        flds = FIELD_SCOPE.get(rule_name)
        for fld, text in (('name', name), ('email', email or ''), ('link', link or '')):
            if flds is not None and fld not in flds:
                continue
            h = _hit(rex, text)
            if h:
                ex = RULE_HIT_EXCLUDE.get(rule_name)
                if ex and ex.fullmatch(str(h)):
                    continue   # 源脚本人工判定的误报命中, 放行
                return (rule_name, f'{fld}:{h}')
    r = _url_checks(link)
    if r:
        return r
    return None


if __name__ == '__main__':
    print(f'禁雷规则 {RULE_COUNT} 条 | 误报保护 {KEEP_COUNT} 条 | slug精确token {len(TOKEN_EXACT)} | 前缀 {len(TOKEN_PREFIX)} | 禁分类 {len(BANNED_URL_CATS)}')
    tests = [
        # (名称, 邮箱, 链接, 期望: None=放行 / True=拦)
        ('Law Tai Hang 畫筆廠', '', 'https://www.hotfrog.hk/company/X/xxx', None),
        ('Bruce Law Stunts', '', '', None),
        ('Christian Louboutin 專門店', '', '', None),
        ('Adva Optical Networking', '', '', None),
        ('Doctor Web', '', '', None),
        ('Dr. Titania Tong', '', 'https://www.hotfrog.hk/company/X/dr-titania-tong/central/dental-care', True),
        ('基督教宣道會', '', '', True),
        ('吉野家', '', '', True),
        ('Wilson Parking', '', '', True),
        ('Orrick', '', '', True),
        ('某某五金工程有限公司', 'enquiry@abchk.com', '', True),
        ('正常实业有限公司', 'info@realfactory.com', 'https://www.hotfrog.hk/company/X/normal-factory/kwun-tong', None),
    ]
    ok = True
    for name, mail, link, expect in tests:
        r = is_mine(name, mail, link)
        got = None if r is None else f'{r[0]} | {r[1]}'
        status = 'OK' if ((expect is None) == (r is None)) else 'FAIL'
        if status == 'FAIL':
            ok = False
        print(f'  [{status}] {name[:26]} -> {got}')
    print('全部通过' if ok else '存在失败')
    sys.exit(0 if ok else 1)
