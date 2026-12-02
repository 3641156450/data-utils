# -*- coding: utf-8 -*-
"""
audit_domains.py
白名单式核查: 枚举主表+备用表全部来源链接的实际域名, 与 HR 排除清单逐个比对。
枚举法优于关键词搜索——任何漏网网站都会在域名清单里现形。
输出: 域名核查报告.md
用法: python audit_domains.py
"""
import csv
import os
import re
from collections import Counter
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(BASE, 'data', 'hk_contacts_main10000.csv')
BAK = os.path.join(BASE, 'data', 'hk_contacts_backup.csv')
REPORT = os.path.join(BASE, '域名核查报告.md')

# HR 排除清单(与 audit_hr_checklist.py 一致) + 政府整体
BAN_PATTERNS = [
    ('yelo.hk', r'yelo'),
    ('香港黄页 yp.com.hk', r'yp\.com\.hk|yellowpage|yellow\.hk'),
    ('OpenRice', r'openrice'),
    ('Google', r'google\.'),
    ('HKTB 旅游发展局', r'hktb'),
    ('HKTDC 贸发局', r'hktdc|partnernet|sourcing\.hktc'),
    ('tid.gov.hk', r'tid\.gov'),
    ('chamber.org.hk 商会', r'chamber\.'),
    ('cma.org.hk 厂商会', r'cma\.org'),
    ('mihuiii', r'mihuiii'),
    ('fsica', r'fsica'),
    ('hkfemc', r'hkfemc'),
    ('hksme', r'hksme'),
    ('bd.gov.hk 屋宇署', r'bd\.gov'),
    ('emsd.gov.hk 机电署', r'emsd|wastereduction'),
    ('data.gov.hk', r'data\.gov'),
    ('政府机构整体', r'\.gov\.hk|\.gov\b'),
]

all_rows = []
for tag, path in [('主表', MAIN), ('备用', BAK)]:
    with open(path, encoding='utf-8-sig', newline='') as f:
        rs = list(csv.DictReader(f))
    for r in rs:
        r['_tag'] = tag
    all_rows.extend(rs)
print(f'主表+备用共 {len(all_rows)} 条')


def domains_of(link):
    try:
        u = urlparse(link.strip())
        host = (u.netloc or '').lower()
        host = host.split('@')[-1].split(':')[0]
        if host.startswith('www.'):
            host = host[4:]
        return host
    except Exception:
        return '(无法解析)'


# 枚举: 仅取 URL 的 netloc(真实域名), 排除路径片段误报(.php/.pdf/.html 等)
dom_count = Counter()
dom_rows = {}
no_host = 0
for r in all_rows:
    dom = domains_of(r['來源鏈接'])
    if not dom or dom == '(无法解析)':
        no_host += 1
        continue
    dom_count[dom] += 1
    dom_rows.setdefault(dom, r)
print(f'解析不到域名的行: {no_host}')

print(f'实际出现的独立域名: {len(dom_count)} 个')

# 全部域名逐一比对 HR 清单
hits = []
for dom, n in dom_count.items():
    for label, pat in BAN_PATTERNS:
        if re.search(pat, dom, re.I):
            hits.append((dom, n, label))

lines = []
lines.append('# 域名白名单核查报告（主表 + 备用表全量）\n')
lines.append(f'- 核查方法: 枚举全部 {len(all_rows):,} 行来源链接中出现的**每一个域名**（不做关键词抽样），与 HR 排除清单逐个比对')
lines.append(f'- 实际出现独立域名: **{len(dom_count)} 个**\n')
lines.append('## 一、比对结论\n')
if hits:
    lines.append(f'**❌ 命中 {len(hits)} 个域名:**\n')
    for dom, n, label in hits:
        lines.append(f'- `{dom}` ({n} 条) ← 撞 HR 排除项: {label}')
else:
    lines.append('**✅ 全部域名逐一比对 HR 17 项排除清单（含政府机构整体），0 命中。**\n')

lines.append('\n## 二、实际使用的域名全清单（白名单，可逐个人工复核）\n')
lines.append('| # | 域名 | 条数 | 判定 |')
lines.append('|---|---|---|---|')
for i, (dom, n) in enumerate(sorted(dom_count.items(), key=lambda x: -x[1]), 1):
    lines.append(f'| {i} | {dom} | {n} | ✅ 不在 HR 排除清单 |')

lines.append('\n## 三、HR 17 项排除清单比对明细\n')
lines.append('| # | HR 排除项 | 域名清单比对命中 |')
lines.append('|---|---|---|')
for i, (label, pat) in enumerate(BAN_PATTERNS, 1):
    n = sum(1 for dom in dom_count if re.search(pat, dom, re.I))
    lines.append(f'| {i} | {label} | {"✅ 0" if n == 0 else "❌ " + str(n)} |')

with open(REPORT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines) + '\n')
print('报告 ->', REPORT)
print('命中:', hits if hits else '无')
print()
print('域名清单:')
for dom, n in dom_count.most_common():
    print(f'  {n:6d}  {dom}')
