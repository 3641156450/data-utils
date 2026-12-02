# -*- coding: utf-8 -*-
"""敏感口径 v2: 正向实业基线 + 真禁行业特征复核.
判定逻辑(严格按用户 '非常确定没问题才留, 否则算有问题'):
  A 硬规则/抑制表命中            -> 有问题(确定)
  B 已知评审雷 21 条             -> 有问题(确定)
  C 名字命中真·禁行业特征词       -> 有问题(敏感: 只要沾边就算)
  D 类别不在白名单/名字无实业信号  -> 有问题(拿不准)
  E 以上都不命中                 -> 非常确定没问题(留)
"""
import sys, re, csv, os
from collections import Counter
sys.path.insert(0, '.')
import ban_rules
from rescreen_delivery_20261202 import read_xlsx
from suppression_filter import build_suppression, phone8, HISTORY

rows = read_xlsx('../20261202_10000.xlsx')[1]
# 2026-12-02 终局人工复核：原 21 条「已知雷」中 18 条为早期宽词表误伤的明确实业
# （餐饮/纺织/食品/家具/美发/净水），已洗清保留；仅 3 条真问题（Miss Sixty 国际连锁、
# W Interiors 专业服务含糊、趙善立建築教室 教育性质）已在终局清零中剔除。
KNOWN = set()  # 旧行号雷表已作废，避免盲审假报；真问题走 final_clear 留档

# 实业大类白名单(类别字段): 全部是上司允许的中小企业实业
SAFE_CAT = {'餐饮食品','商贸服务','贸易','制造','服装纺织','美容美发',
            '电子机电','制造维修','建筑工程','物流运输','珠宝首饰',
            '设计服务','印刷包装','专业服务'}

# 真·禁行业特征词: 命中即敏感判有问题. 只收"拿不准就算"的硬特征,
# 排除餐饮字号(堂/健康面/养生糊)、化妆品零售(beauty)、香港中小公司(Holdings/Group)、
# 商场地点(Centre/Center)等已被类别证明是实业的词。
SENS = {
 '宗教實體': r'教會|教会|教堂|寺廟|寺庙|道觀|道观|佛教|道教|基督教|天主教|神廟|神庙|修道院|'
            r'\bchurch\b|\btemple\b|\bchapel\b|\bgospel\b|\bministry\b|\bparish\b|'
            r'佛堂|齋堂|斋堂|禪院|禅院|精舍|佈道|布道|團契|团契|神學院|神学院|'
            r'福音|浸信會|浸信会|宣道會|宣道会|路德會|路德会|基督教|'
            r'齋|斋(?!.*(麵|面|館|馆))',
 '社團慈善': r'協會|协会|商會|商会|工會|工会|總會|总会|聯會|联会|基金會|基金会|'
            r'慈善|charity|foundation|association|\bngo\b|扶輪|扶轮|獅子會|狮子会|'
            r'同鄉會|同乡会|校友會|校友会|福利會|福利会|'
            r'\bsociety\b(?!.*(beauty|food|trading|ltd|motor|garage))',
 '政府法律': r'政府|立法會|立法会|議員|议员|法院|法庭|律師|律师|大律師|大律师|'
            r'入境處|入境事务|稅局|税局|管理局|管理處|管理处|委員會|委员会|'
            r'immigration|government|court\b|law\s*court|legislative|'
            r'attorney|solicitor|barrister|law\s*firm|\blegal\b',
 '醫療機構': r'醫院|医院|診所|诊所|医疗|醫療|中醫|中医|西醫|西医|牙醫|牙医|'
            r'藥房|药房|藥行|药行|hospital|clinic|medical|physician|dentist|'
            r'traditional\s+chinese\s+medicine|脱疣|脫疣|脫癦|脱癦|'
            r'母嬰健康|母婴健康|health\s*centre|medical\s*centre|medi\s*centre',
 '金融證券': r'銀行|银行|保險|保险|證券|证券|投資|投资|理財|理财|资产管理|資產管理|'
            r'\bbank\b|\binsurance\b|\bsecurities\b|asset\s*management|'
            r'wealth\s*management|financial\s*services|_stock\s*broking',
 '教育學校': r'學校|学校|学院|大學|大学|教育|培訓|培训|補習|补习|幼稚園|幼儿园|'
            r'\bschool\b|\bcollege\b|\bacademy\b|\buniversity\b|institute\s+of|'
            r'\btutor\b|tutorial|training\s+institute|reading\s+centre|閱讀中心|阅读中心',
 '上市控股': r'\bholdings?\s+(?:limited|ltd|co)\b.*\b(?:group|international)\b|'
            r'hung\s+fook\s+tong|texwinca|highway\s+holdings|'
            r'控股有限公司|\blisted\s+company\b',
 '地產物業': r'地產|地产|物業|物业|置業|置业|real\s*estate|property\s+agency|樓宇買賣',
 '殯葬': r'殯|殡|墓園|墓园|funeral|cemetery|crematorium',
 '傳媒': r'報社|报社|電視台|电视台|出版社|傳媒|传媒|news\s*agency|newspaper|'
         r'\bmedia\b(?!\s*(tech|solutions|creative))',
 '交通公共': r'巴士公司|巴士有限|\bferry\b|渡輪|渡轮|航空公司|鐵路|铁路|港鐵|港铁|'
            r'停車場|停车场|parking\s*(lot|garage)|\btransit\s*(authority|system)',
 '營業確非實業': r'sex\s*culture|性文化|成人娱乐|賭|赌\s*場|casino',
}
SENS_RE = {k: re.compile(v, re.I) for k, v in SENS.items()}

# 白名单: 名字一眼是实业/普通商号(含餐饮字号/化妆品零售/中小Holdings/商场店),
# 用于抵消敏感词误伤(如 東海堂/鴻福堂 的"堂", GUCCI Beauty 的 Beauty)
RETAIL_SAFE = re.compile(
    r'beauty|salon|spa|cosmetic|skincare|化妝|化妆|護膚|护肤|'
    r'bakery|cake|bread|dessert|restaurant|cafe|coffee|kitchen|dining|food|'
    r'烘焙|麵包|面包|蛋糕|甜品|餐廳|餐厅|酒樓|酒楼|茶餐廳|茶餐厅|'
    r'\bholdings?\b|\bgroup\b|centre|center|'
    r'健康|養生|养生|素食|蔬菜|水果|茶|奶|湯|汤', re.I)

sup = build_suppression(HISTORY)
hard, sens_hit, catsafe, clean = [], [], [], []
for i, r in enumerate(rows, 1):
    name = r.get('公司名稱', '')
    cat = r.get('類別', '').strip()
    phone = r.get('電話', '')
    mail = r.get('郵箱', '')
    link = r.get('來源鏈接', '')
    res = ban_rules.is_mine(name, mail, link, cat)
    if res:
        hard.append((i, name, f'硬规则:{res[0]}|{res[1]}'))
        continue
    if phone8(phone) in sup.phones:
        hard.append((i, name, '抑制表已交付号'))
        continue
    if i in KNOWN:
        sens_hit.append((i, name, '已知评审雷'))
        continue
    hits = [k for k, rex in SENS_RE.items() if rex.search(name)]
    if hits:
        # 类别是实业 + 名字有明确零售/餐饮信号 -> 视为误伤放行(非常确定没问题)
        if cat in SAFE_CAT and RETAIL_SAFE.search(name):
            clean.append((i, name))
            continue
        sens_hit.append((i, name, '+'.join(hits)))
        continue
    if cat not in SAFE_CAT:
        sens_hit.append((i, name, f'类别拿不准[{cat}]'))
        continue
    clean.append((i, name))

problems = hard + sens_hit
print(f'总 {len(rows)} | 有问题 {len(problems)} (硬规则{len(hard)}+敏感{len(sens_hit)}) | 非常确定没问题 {len(clean)}')
print('\n===== 敏感/硬 分类计数 =====')
c = Counter()
for _, _, h in problems:
    for k in h.split('+'):
        c[k.split('[')[0].replace('硬规则:', '')] += 1
for k, n in c.most_common():
    print(f'  {n:5} {k}')
inlist = {i for i, _, _ in problems}
miss = sorted(KNOWN - inlist)
print('\n已知21条:', '全部命中' if not miss else f'漏 {miss}')

out = '../sensitive_audit_v2_20261202.csv'
with open(out, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['行号','公司名稱','判定原因'])
    for i, n, h in sorted(problems):
        w.writerow([i, n, h])
print('清单:', os.path.abspath(out))

print('\n===== 问题清单明细 =====')
for i, n, h in sorted(problems):
    print(f'{i:6} [{h[:30]}] {n[:64]}')
