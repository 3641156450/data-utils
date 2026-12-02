# -*- coding: utf-8 -*-
"""
mine_sweep_final.py — 第 5 轮独立排雷（全新角度，不依赖旧审计脚本）
对主表 10,000 条逐行做 5 维深扫:
  A. 类别字段(類別)行业词典扫描 —— 旧审计只扫了公司名, 类别字段是盲区
  B. 邮箱域名全枚举 —— 逐个域名人工判雷(gov/edu/org/名录/系统地址)
  C. 来源链接 netloc+path 全枚举 —— 域名级比对 HR 禁站清单
  D. 扩展行业词典扫公司名(比 build_main_10000 的 EXCLUDE 更宽: 护理/安老/兑换/找换/按揭/福音/公證/檢驗/秘書/政府署处扩展)
  E. 政府机构扩展词表(比 GOV_ENTITY 更全: 漁護/康文/運輸/水務/渠務/規劃/地政/差餉/破產/司法機構/court/legco/ofca...)
另: 全列 token 扫描(YP/OpenRice/yelo/HKTDC/HKTB/chamber/cma/mihuiii/fsica/hkfemc/hksme/google 采购链接)
输出: 排雷报告_第5轮.md + 终判清单(真雷/误报人工判定用)
用法: python mine_sweep_final.py
"""
import csv
import os
import re
import sys
from collections import Counter
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
# 用法: python mine_sweep_final.py [数据文件名(相对 data/) 默认 hk_contacts_main10000.csv]
TARGET_FILE = sys.argv[1] if len(sys.argv) > 1 else 'hk_contacts_main10000.csv'
SUFFIX = '_备用表' if 'backup' in TARGET_FILE else ''
MAIN_CSV = os.path.join(BASE, 'data', TARGET_FILE)
REPORT = os.path.join(BASE, f'排雷报告_第5轮{SUFFIX}.md')

rows = list(csv.DictReader(open(MAIN_CSV, encoding='utf-8-sig')))
print(f'加载主表: {len(rows)} 条')

# ============ A. 类别字段行业词典 ============
CAT_BAN = re.compile(
    r'醫|医疗|診|药|牙|护理|護理|安老|復康|康复|治療|治疗|眼鏡科|驗身|'
    r'律|法律|法律服務|legal|law\b|'
    r'教育|學校|培训|培訓|學院|school|education|academy|tutor|'
    r'宗教|教会|教會|church|temple|福音|基督|天主教|佛教|'
    r'金融|銀行|银行|保險|保险|證券|证券|投資|投资|財務|财务|信貸|信贷|按揭|兌換|兑换|找換|找换|貸款|贷款|'
    r'financ|bank|insurance|securit|loan|mortgage|'
    r'秘書|秘书|secretarial|company registration|'
    r'政府|government|gov\b', re.I)

# ============ D. 扩展行业词典(公司名) ============
NAME_WIDE = re.compile(
    # 医疗扩展
    r'護老|安老|復康|康复|物理治療|职业治疗|職業治療|脊醫|脊医|眼科|皮膚|婦產|兒科|骨科|針灸|推拿|'
    r'牙科技工|假牙|義肢|助聽|拐杖|醫療器材|医疗器材|醫療設備|医疗设备|醫學|医学|藥劑|药剂|西藥|西药|'
    r'中藥|中药|草藥|草药|營養品|营养品|保健品|化驗|化验|體檢|体检|nursing|physiotherap|chiropract|'
    r'ophthalm|dermat|pediatric|orthopa|acupuncture|laborator|diagnostic|'
    # 法律扩展
    r'大律師|大律师|律師行|律师行|律師事務|律师事务所|notar|公證處|公証處|'
    # 教育扩展
    r'教育中心|教育機構|補習社|課程中心|幼稚園|幼儿园|書院|书院|教研|'
    # 宗教扩展
    r'福音|基督|天主教|佛學|佛学|靈修|灵修|传道|傳道|宣教|彌撒|弥撒|清真|'
    # 金融扩展
    r'兌換|兑换|找換|找换|按揭|貸款|贷款|放債|放债|典當|典当|金業|金铺|金鋪|'
    r'money exchange|money chang|lending|pawn|forex|'
    # 秘书/公司注册扩展
    r'秘書|秘书|公司註冊|公司注册|註冊服務|注册服务|商業登記|商业登记|'
    # 政府/公共
    r'署\b|處\b|局\b|公署|委員會|委员会', re.I)
NAME_WIDE_WHITELIST = re.compile(
    # 误报回收: 正常实业词撞了单字宽词
    r'工程署|五金|模具|螺絲|螺丝|水喉|雲石|云石|罐头|罐頭|鐘表|钟表|眼鏡|眼镜|'
    r'電鍍|电镀|印刷|包装|包裝|物流|貨運|货运|運輸|运输|建築|建筑|裝飾|装饰|'
    # 第5轮人工判定误报: 書局=书店零售 / 金業=金银首饰业总会会员(珠宝实业) / 視光學=眼镜制造 / court=屋苑名
    r'書局|书局|金業|金业|視光學|视光学|光學|光学|石材護理|石材护理|'
    r'Emission Laboratory|屋苑|\bCourt\b(?!.*處)', re.I)

# ============ E. 政府机构扩展词 ============
GOV_WIDE = re.compile(
    r'漁護署|渔护署|康文署|運輸署|运输署|水務署|水务署|渠務署|渠务署|規劃署|规划署|地政總署|地政总署|'
    r'差餉|差饷|破產管理|破产管理|知識產權署|知识产权署|社會福利署|社会福利署|郵政署|邮政署|'
    r'影視處|影视处|通訊事務|通讯事务|平機會|平机会|申訴專員|申诉专员|司法機構|司法机构|'
    r'裁判處|裁判院|法院|court\b|legco|ofca|ird\.gov|gov\.hk|\.gov\b|'
    r'醫管局|医管局|房屋委員會|房屋委员会|市建局|市區重建|市区重建|機場管理局|机场管理局|'
    r'貿易發展局|贸易发展局|旅遊發展局|旅游发展局|金融管理局|金管局|證監會|证监会|'
    r'消防處|消防处|入境事務|入境事务|選舉管理|选举管理|統計處|统计处|勞工處|劳工处', re.I)

# ============ C. HR 禁站清单(域名级) ============
BANNED_DOMAINS = [
    'yp.com.hk', 'openrice.com', 'yelo.hk', 'tdctrade.com', 'hktdc.com',
    'discoverhongkong.com', 'tid.gov.hk', 'chamber.org.hk', 'cma.org.hk',
    'mihuiii.org.hk', 'fsica.org', 'hkfemc.org.hk', 'hksme.org',
    'bd.gov.hk', 'emsd.gov.hk', 'data.gov.hk', 'partnernet.hktdc.com',
]
BANNED_TOKEN = re.compile(
    r'\byp\.com\.hk|openrice|yelo\.hk|hktdc|tdctrade|discoverhongkong|hktb\b|'
    r'chamber\.org|cma\.org\.hk|mihuiii|fsica|hkfemc|hksme|'
    r'\.gov(\.hk)?\b|gcn\.gov|bd\.gov|emsd|data\.gov|tid\.gov|'
    r'google\.com/group|group\.calendar|docs\.google|sites\.google|googlegroups', re.I)

issues = Counter()
detail = {}


def add(cat, r, extra=''):
    issues[cat] += 1
    detail.setdefault(cat, []).append(
        f"{r['公司名稱'][:45]} | {r['電話']} | {r['類別']} | {r['郵箱'][:40]} | {r['來源鏈接'][:70]} {extra}")


for r in rows:
    name = r['公司名稱']
    cat = r['類別']
    mail = r['郵箱']
    link = r['來源鏈接']
    src = r['數據源']

    # A. 类别字段
    if CAT_BAN.search(cat):
        add('A-类别字段命中行业禁词', r)

    # B. 邮箱域名
    m = re.search(r'@([A-Za-z0-9.\-]+)', mail)
    if m:
        dom = m.group(1).lower()
        if dom.endswith('.gov.hk') or dom.endswith('.gov') or '.gov.' in dom:
            add('B-邮箱为政府域名', r)
        if dom.endswith('.edu.hk') or dom.endswith('.edu'):
            add('B-邮箱为教育域名', r)
        if BANNED_TOKEN.search(mail):
            add('B-邮箱含禁站token', r)
        if dom in ('example.com', 'test.com', 'email.com', 'localhost', 'domain.com'):
            add('B-占位邮箱', r)
        if re.match(r'^(noreply|no-reply|donotreply|postmaster|webmaster|abuse|admin)@', mail, re.I):
            add('B-系统邮箱(非企业联系人)', r)

    # C. 来源链接域名
    try:
        net = (urlparse(link).netloc or '').lower()
    except ValueError:
        net = ''
    for bd in BANNED_DOMAINS:
        if net == bd or net.endswith('.' + bd):
            add('C-来源链接命中HR禁站域名', r, f'[域={bd}]')
            break

    # D. 扩展行业词典(公司名) —— 命中但不在白名单才报
    hit = NAME_WIDE.search(name)
    if hit and not NAME_WIDE_WHITELIST.search(name):
        add('D-公司名扩展行业词典命中', r, f'[词={hit.group(0)}]')

    # E. 政府机构扩展词(任一列) —— court/OFCa 已知误报(屋苑名/URL base64 id 子串), 回收
    blob = f"{name} {mail} {link} {src}"
    ghit = GOV_WIDE.search(blob)
    if ghit and not NAME_WIDE_WHITELIST.search(name):
        w = ghit.group(0)
        if w.lower() == 'court' or w.lower() == 'ofca':
            ghit = None  # 人工判定误报: court=屋苑名, OFCA 撞 URL base64 id
    if ghit and not NAME_WIDE_WHITELIST.search(name):
        add('E-政府机构扩展词命中', r, f'[词={ghit.group(0)}]')

    # 全列禁站 token(链接/邮箱/数据源)
    tok = BANNED_TOKEN.search(f"{link} {mail} {src}")
    if tok:
        add('F-全列禁站token命中', r, f'[词={tok.group(0)}]')

# 邮箱域名全枚举(供人工判雷)
email_domains = Counter()
for r in rows:
    m = re.search(r'@([A-Za-z0-9.\-]+)', r['郵箱'])
    if m:
        email_domains[m.group(1).lower()] += 1

# 链接域名全枚举
link_domains = Counter()
for r in rows:
    try:
        net = (urlparse(r['來源鏈接']).netloc or '').lower()
        if net:
            link_domains[net] += 1
    except ValueError:
        pass

# 重复终检
ph = Counter(re.sub(r'\D', '', r['電話'])[-8:] for r in rows)
dup_ph = {k: v for k, v in ph.items() if v > 1}
nk = Counter(re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', r['公司名稱'].lower()) for r in rows)
dup_nm = {k: v for k, v in nk.items() if v > 1 and k}

# ============ 报告 ============
ok = sum(issues.values()) == 0 and not dup_ph and not dup_nm
L = []
L.append('# 排雷报告 — 第 5 轮独立深扫\n')
L.append('- 时间: 2026-11-20  |  对象: `data/hk_contacts_main10000.xlsx/.csv` 全部 10,000 条')
L.append('- 本轮为全新独立脚本(`mine_sweep_final.py`), 与前四轮审计不共享判定逻辑\n')
L.append('## 一、结论\n')
if ok:
    L.append('**✅ 本轮 0 雷**\n')
else:
    L.append(f'**❌ 命中 {sum(issues.values())} 处, 需逐条判定**\n')
L.append('| 检查维度 | 命中数 |')
L.append('|---|---|')
dims = ['A-类别字段命中行业禁词', 'B-邮箱为政府域名', 'B-邮箱为教育域名', 'B-邮箱含禁站token',
        'B-占位邮箱', 'B-系统邮箱(非企业联系人)', 'C-来源链接命中HR禁站域名',
        'D-公司名扩展行业词典命中', 'E-政府机构扩展词命中', 'F-全列禁站token命中']
for d in dims:
    L.append(f'| {d} | {"✅ 0" if issues[d]==0 else "❌ "+str(issues[d])} |')
L.append(f'| 电话重复 | {"✅ 0" if not dup_ph else "❌ "+str(len(dup_ph))} |')
L.append(f'| 公司名重复 | {"✅ 0" if not dup_nm else "❌ "+str(len(dup_nm))} |')
L.append('')
L.append('## 二、邮箱域名全枚举(共 %d 个)\n' % len(email_domains))
L.append('| 域名 | 条数 |')
L.append('|---|---|')
for k, v in email_domains.most_common():
    flag = ''
    if any(s in k for s in ('gov', 'edu', 'google', 'openrice', 'yp.com')):
        flag = ' ⚠️'
    L.append(f'| {k} | {v}{flag} |')
L.append('')
L.append('## 三、来源链接域名全枚举(共 %d 个)\n' % len(link_domains))
L.append('| 域名 | 条数 |')
L.append('|---|---|')
for k, v in link_domains.most_common():
    L.append(f'| {k} | {v} |')
if detail:
    L.append('\n## 四、命中明细(全部)\n')
    for c, exs in detail.items():
        L.append(f'\n**{c} ({issues[c]})**')
        for e in exs:
            L.append(f'- {e}')
with open(REPORT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(L) + '\n')
print('报告 ->', REPORT)
print('问题总数:', sum(issues.values()), '| 电话重复:', len(dup_ph), '| 名重复:', len(dup_nm))
if issues:
    for c, n in issues.most_common():
        print('  ❌', c, n)
sys.exit(0 if ok else 1)
