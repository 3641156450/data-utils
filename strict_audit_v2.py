#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""换角度严格核对 v2 —— 独立于此前8轮静态核验。
新角度: 20xx虚拟号/乱码/公司名异常/地址交叉重复/隐晦行业/来源链接/字段完整。
只读,不改数据。输出 STRICT_AUDIT_V2.md 报告。
"""
import json, re, os, csv
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(BASE + '/data/final_10000.json', encoding='utf-8'))
findings = []

def rec(section, level, msg, examples=None):
    findings.append((section, level, msg, examples or []))

# ========== 1. 20xx 虚拟转接号 (此前记忆: 20xx 是真虚拟号,2开头固话别误报) ==========
p20 = [x for x in d if x['_rawphone'].startswith('20')]
rec('1.虚拟号段', 'FAIL' if p20 else 'PASS', f'20xx虚拟转接号: {len(p20)} 条',
    [f"{x['公司名稱'][:40]}|{x['電話']}" for x in p20[:15]])
# 2开头固话细查: 20/21/22/23/24/25/26/27/28/29
seg2 = Counter(x['_rawphone'][:2] for x in d if x['_rawphone'].startswith('2'))
rec('1.虚拟号段', 'INFO', f'2开头固话号段分布: {dict(sorted(seg2.items()))}')

# ========== 2. 中文乱码 / 实体残留 / 异常字符 ==========
garb = re.compile(r'ï¿½|Ã[^\x00-\x7f]|Â|â€|&amp;|&nbsp;|&#\d+|\\u[0-9a-f]{4}|\ufffd|\?{3,}')
gar = [x for x in d if garb.search(x['公司名稱'])]
rec('2.乱码实体', 'FAIL' if gar else 'PASS', f'公司名乱码/HTML实体残留: {len(gar)} 条',
    [repr(x['公司名稱']) for x in gar[:15]])

# ========== 3. 公司名异常 (过短/过长/纯数字/含电话/首尾空格/连续空格) ==========
# 中文2字港式商号(和記/何藻等)属合法,仅纯英文<=2字符或1字符才算异常
short = [x for x in d if (len(re.sub(r'\s','',x['公司名稱'])) < 3
          and not re.search(r'[\u4e00-\u9fff]', x['公司名稱']))]
longn = [x for x in d if len(x['公司名稱']) > 120]
digit = [x for x in d if re.fullmatch(r'[\d\s]+', x['公司名稱'])]
space = [x for x in d if x['公司名稱'] != x['公司名稱'].strip() or '  ' in x['公司名稱']]
rec('3.公司名异常', 'FAIL' if (short or longn or digit or space) else 'PASS',
    f'过短{len(short)} / 过长{len(longn)} / 纯数字{len(digit)} / 空格异常{len(space)}',
    [repr(x['公司名稱']) for x in (short+longn+digit+space)[:15]])

# ========== 4. 隐晦行业词 (金融/医疗/法律/教育的深层词, 首轮正则可能漏) ==========
deep = re.compile(
    r'asset management|wealth|capital|ventures|holdings|securities|advisory|consulting|'
    r'leasing|credit|mortgage|underwrit|broker|fund management|private equity|'
    r'insurance|assurance|reinsur|actuar|pharma|biotech|clinic|diagnostic|laborator|'
    r'dental|optomet|pediatric|psycholog|veterinar|attorney|notary|barrister|'
    r'amenities|tutorial|kindergarten|academy|institute of|seminary|'
    r'資產管理|財富|資本|創投|風險投資|融資|信貸|按揭|證券|承保|經紀|基金管理|私募|'
    r'租賃|保險|製藥|生物科技|診斷|檢測中心|化驗|牙科|驗光|心理|獸醫|律師|公證|'
    r'補習|幼稚園|幼兒園|學院|研究院|神學院', re.I)
# 只标"疑似",需人工甄别(香港实业商号大量带资本/国际/集团)
deep_hits = [x for x in d if deep.search(x['公司名稱'])]
rec('4.隐晦行业', 'REVIEW', f'隐晦行业词命中 {len(deep_hits)} 条(需甄别是否真金融/医疗/实业商号)',
    [f"{x['公司名稱'][:50]}|{x['類別']}" for x in deep_hits[:25]])

# ========== 5. 地址交叉重复 (同地址+相似公司名 = 潜在漏网重复) ==========
addr_map = defaultdict(list)
for x in d:
    a = re.sub(r'\s+','', x.get('_address','')).lower()
    if len(a) > 12:
        addr_map[a].append(x)
cross = []
for a, group in addr_map.items():
    if len(group) > 1:
        # 同地址多条, 检查公司名是否有包含关系
        for i in range(len(group)):
            for j in range(i+1, len(group)):
                n1 = re.sub(r'[^a-z0-9\u4e00-\u9fff]','',group[i]['公司名稱'].lower())
                n2 = re.sub(r'[^a-z0-9\u4e00-\u9fff]','',group[j]['公司名稱'].lower())
                if n1 in n2 or n2 in n1 or (len(n1)>8 and len(n2)>8 and n1[:12]==n2[:12]):
                    cross.append((group[i],group[j]))
rec('5.地址交叉重复', 'FAIL' if cross else 'PASS', f'同地址+相似公司名疑似重复 {len(cross)} 对',
    [f"{g[0]['公司名稱'][:35]}|{g[0]['電話']} <> {g[1]['公司名稱'][:35]}|{g[1]['電話']}" for g in cross[:20]])

# ========== 6. 电话前缀异常 (0/1开头非法, 或0开头假号码) ==========
badpre = [x for x in d if x['_rawphone'][0] in '01']
rec('6.号码前缀', 'FAIL' if badpre else 'PASS', f'0/1开头非法号码 {len(badpre)} 条',
    [x['電話'] for x in badpre[:10]])

# ========== 7. 邮箱列 (应全空, 检查是否有伪造) ==========
mail = [x for x in d if x.get('郵箱','').strip()]
rec('7.邮箱列', 'INFO', f'非空邮箱 {len(mail)} 条(本批按约定留空)',
    [x['郵箱'] for x in mail[:5]])

# ========== 8. 来源链接格式 ==========
badurl = [x for x in d if not re.match(r'https?://', x.get('來源鏈接',''))]
rec('8.来源链接', 'FAIL' if badurl else 'PASS', f'非法来源链接 {len(badurl)} 条',
    [x['來源鏈接'] for x in badurl[:10]])

# ========== 9. 类别空缺 ==========
nocat = [x for x in d if not x.get('類別','').strip()]
rec('9.类别', 'FAIL' if nocat else 'PASS', f'类别空缺 {len(nocat)} 条')

# ========== 10. 号码类型分布合理性 ==========
tc = Counter(x['號碼類型'] for x in d)
rec('10.号码类型', 'INFO', f'固话{tc.get("固話",0)} / 手机{tc.get("手機",0)}')

# ========== 输出报告 ==========
lines = ['# 严格核对报告 v2（换角度，独立于此前8轮）', '']
lines.append(f'核验对象: final_10000.json 共 {len(d)} 条')
lines.append('')
fails = 0
for section, level, msg, ex in findings:
    mark = {'PASS':'✅','FAIL':'❌','REVIEW':'⚠️','INFO':'ℹ️'}[level]
    lines.append(f'## {mark} {section}: {msg}')
    if level == 'FAIL':
        fails += 1
    for e in ex[:12]:
        lines.append(f'   - {e}')
    lines.append('')
lines.append(f'---')
lines.append(f'FAIL 项: {fails}')
open(BASE + '/STRICT_AUDIT_V2.md','w',encoding='utf-8').write('\n'.join(lines))
print('\n'.join(lines))
