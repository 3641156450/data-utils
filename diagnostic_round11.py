# -*- coding: utf-8 -*-
"""第11轮全新角度全方面诊断（只读，不改动数据）"""
import openpyxl, re, collections, sys, unicodedata
sys.stdout.reconfigure(encoding='utf-8')

wb = openpyxl.load_workbook('data/hk_contacts.xlsx', read_only=True, data_only=True)
rows = [r for r in wb['contacts'].iter_rows(values_only=True)]
wb.close()
body = [r for r in rows[1:] if any(c is not None and str(c).strip() for c in r)]
print('总数:', len(body))

# ---------- 1. 公司名 mojibake（UTF-8被误读为latin1）系统扫描 ----------
# 中文UTF-8误读成latin1会产生大量 Latin-1补充区字符
MOJI = re.compile(r'[\u00c0-\u00ff\u0080-\u009f]')
moji_hits = []
for r in body:
    name = str(r[0] or '')
    if MOJI.search(name):
        moji_hits.append((name, str(r[1])))
print('\n[1] 公司名疑似乱码(mojibake):', len(moji_hits))
for n, p in moji_hits[:40]:
    print('   ', repr(n), p)

# ---------- 2. 公司名异常字符（控制字符/零宽/换行/超短/纯数字） ----------
weird = []
for r in body:
    name = str(r[0] or '')
    if (len(name.strip()) < 3 or
        re.search(r'[\x00-\x1f\x7f\u200b-\u200f\ufeff]', name) or
        re.fullmatch(r'[\d\s]+', name) or
        '\n' in name or '\r' in name):
        weird.append((name, str(r[1])))
print('\n[2] 公司名异常(超短/控制字符/纯数字/换行):', len(weird))
for n, p in weird[:40]:
    print('   ', repr(n), p)

# ---------- 3. 号码类型标注一致性（前缀 vs landline/mobile） ----------
mismatch = []
for r in body:
    tel = re.sub(r'\D', '', str(r[1] or ''))
    if tel.startswith('852'):
        tel = tel[3:]
    typ = str(r[2] or '')
    first = tel[0] if tel else ''
    # 手机: 5/6/9 (及4/7/8); 固话: 2/3
    expect_mobile = first in '456789'
    expect_land = first in '23'
    if typ == 'mobile' and expect_land:
        mismatch.append((str(r[0]), str(r[1]), typ, first))
    if typ == 'landline' and expect_mobile:
        mismatch.append((str(r[0]), str(r[1]), typ, first))
print('\n[3] 号码类型标注不一致:', len(mismatch))
for x in mismatch[:40]:
    print('   ', x)

# ---------- 4. 香港号码格式有效性（长度/前缀） ----------
badphone = []
for r in body:
    tel = re.sub(r'\D', '', str(r[1] or ''))
    if tel.startswith('852'):
        tel = tel[3:]
    if len(tel) != 8 or tel[0] not in '23456789':
        badphone.append((str(r[0]), str(r[1])))
print('\n[4] 号码格式异常(非8位/非法前缀):', len(badphone))
for x in badphone[:40]:
    print('   ', x)

# ---------- 5. 同电话多公司 ----------
telmap = collections.defaultdict(list)
for r in body:
    tel = re.sub(r'\D', '', str(r[1] or ''))
    telmap[tel].append(str(r[0]))
dups = {k: v for k, v in telmap.items() if len(v) > 1}
print('\n[5] 同电话多公司:', len(dups))
for k, v in list(dups.items())[:40]:
    print('   ', k, '->', v)

# ---------- 6. 来源链接完整性 ----------
badurl = []
for r in body:
    u = str(r[5] or '')
    if not u.startswith('https://www.yelo.hk/') or ' ' in u:
        badurl.append((str(r[0]), u))
print('\n[6] 来源链接异常:', len(badurl))
for x in badurl[:40]:
    print('   ', x)

# ---------- 7. 行业排除词深度扫描（中英文，全列） ----------
EXCLUDE = [
    # 医疗
    'clinic','hospital','dental','dentist','medical','pharmacy','pharmaceutical','healthcare','nursing','doctor','surgery','veterinar','中醫','西医','诊所','醫院','医院','藥房','药房','牙科',
    # 法律
    'law firm','lawyer','solicitor','barrister','legal','attorney','notary','律師','律师','法律',
    # 教育
    'school','college','university','education','academy','institute of','tutorial','幼兒','幼稚','學校','学校','教育','大學','大学','培訓','培训',
    # 宗教
    'church','temple','mosque','religious','buddhist','taoist','christian','教會','教会','寺廟','寺庙','道觀','道观','教堂','宗教',
    # 金融
    'bank','insurance','securities','asset management','fund management','investment','finance','financial','capital','wealth','stock','futures','hedge','banking','veggie','銀行','银行','保险','保險','證券','证券','金融','投資','投资','基金','资产管理',
    # 秘书/公司服务
    'company secretary','secretarial','incorporation','company formation','business centre','virtual office','serviced office','公司秘書','公司秘书','秘書','秘书','註冊公司','注册公司',
    # 政府/机构
    'government','ministry','department of','legislative','district council','hospital authority','government school','政府','立法會','立法会','區議會','区议会','議員','议员','辦事處','办事处',
    # 非企业
    'association','society','foundation','federation','chamber of commerce','工會','工会','協會','协会','基金會','基金会','聯合會','联合会','商會','商会',
]
hits = collections.defaultdict(list)
for r in body:
    name = str(r[0] or '').lower()
    for kw in EXCLUDE:
        if kw in name:
            hits[kw].append((str(r[0]), str(r[1])))
print('\n[7] 行业排除词命中:', sum(len(v) for v in hits.values()), '分', len(hits), '个词')
for kw, v in sorted(hits.items(), key=lambda x: -len(x[1])):
    print('   [%s] %d -> %s' % (kw, len(v), [x[0] for x in v[:3]]))

# ---------- 8. 公司名重复（归一化后） ----------
norm = collections.defaultdict(list)
for r in body:
    n = re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', str(r[0] or '').lower())
    if n:
        norm[n].append(str(r[0]))
dupname = {k: v for k, v in norm.items() if len(v) > 1}
print('\n[8] 归一化公司名重复:', len(dupname))
for k, v in list(dupname.items())[:40]:
    print('   ', k, '->', v)

# ---------- 9. 电话前缀分布（虚拟号/特殊号段复查） ----------
pref = collections.Counter()
for r in body:
    tel = re.sub(r'\D', '', str(r[1] or ''))
    if tel.startswith('852'):
        tel = tel[3:]
    pref[tel[:2]] += 1
print('\n[9] 电话前2位分布:', sorted(pref.items()))

print('\n=== 诊断完成 ===')
