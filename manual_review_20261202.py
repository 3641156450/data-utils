# -*- coding: utf-8 -*-
"""人工评审辅助: 对净件做多维交叉核查, 打印供肉眼判定的样本.
不改动任何文件. 角度:
  1. R3 残留(名嵌网址/单字名/名含8位电话)
  2. 独立盲审关键词表(与 ban_rules 不依赖)交叉验证禁行业漏网
  3. 已知误伤族核对(琴行/消防工程/政府认证等应放行)
  4. 同名多号宽松复查(去空格/括号/繁简后缀后是否仍同名多号)
  5. 类别/号段/邮箱域分布
用法: python -X utf8 manual_review_20261202.py [--input CSV]
"""
import argparse, csv, os, re, sys
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import ban_rules
from suppression_filter import phone8

# 独立盲审关键词(不带 ban_rules 的 KEEP/前置逻辑, 纯命中给人工看)
BLIND = {
    '医疗': r'牙醫|牙科|診所|诊所|醫院|医院|藥房|药房|痛症|跌打|理療|物理治療|獸醫|兽医|醫務|医务|健康中心',
    '教育': r'小學|小学|中學|中学|幼稚園|幼儿园|大學|大学|書院|书院|補習|补习|培訓|培训|教育|導師|导师|語言學校|music academy|藝術學院',
    '法律': r'律師|律师|大律師|法律|法庭|法院|公證|公证|訴訟|诉讼',
    '宗教': r'教會|教会|教堂|寺廟|寺庙|道觀|道观|佛教|基督教|清真|church| temple',
    '金融': r'銀行|银行|保險|保险|證券|证券|投資|投资|信貸|信贷|資產管理|资产管理|財務|财务|金融|financ|理财',
    '政府': r'政府|立法會|立法会|議員|议员|區議會|区议会|警署|警察|消防處|消防局|海關|海关|入境處|稅務局',
    '协会': r'協會|协会|基金會|基金会|工會|工会|商會|商会|聯盟|联盟|學會|学会|total association',
    '上市': r'控股|集團|集团|股份|有限公司.*上市|中石化|中石油|港交所',
    '殡葬': r'殯儀|殡仪|棺|墓園|墓园|骨灰|安葬',
    '证券会计': r'會計|会计|審計|审计|稅務顧問|税务顾问|核數',
    '地产': r'地產|地产|置業|置业|物業|物业|房屋中介|中原|利嘉閣|美聯',
    '秘书公司': r'秘書|秘书|公司註冊|公司注册|秘書服務|秘书服务',
    '黄页/禁源': r'yp\.com\.hk|mingluji|openrice|hktdc|yellowpage|黄页|黃頁|data\.gov\.hk',
}
KEEP_SAMPLES = re.compile(r'琴行|消防工程|政府認證|政府認可|消防器材|防火門|音樂學院')


def name_norm(s):
    """宽松归一化: 去空格/括号/常见公司后缀, 用于同名多号复查."""
    s = (s or '').lower()
    s = re.sub(r'[\s()（）\-—&.,]', '', s)
    s = re.sub(r'(有限公司|股份有限公司|limited|ltd|company|co|hk|hosk)', '', s)
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', default=os.path.join(BASE, 'rescreen_kept_20261202.csv'))
    args = ap.parse_args()
    rows = list(csv.DictReader(open(args.input, encoding='utf-8-sig')))
    print(f'评审净件 {len(rows)} 行\n')

    # 1. R3 残留
    print('===== 1. R3 残留检查 =====')
    short = [r for r in rows if len((r.get('公司名稱') or '').strip()) < 2]
    embed = [r for r in rows if re.search(r'https?://|www\.|\.com|\.hk', r.get('公司名稱', ''), re.I)]
    digit = [r for r in rows if re.search(r'(?<!\d)\d{8}(?!\d)', r.get('公司名稱', ''))]
    nophone = [r for r in rows if not phone8(r.get('電話', ''))]
    print(f'单字名 {len(short)} | 名嵌网址 {len(embed)} | 名含8位电话 {len(digit)} | 电话空 {len(nophone)}')
    for r in (short + embed + digit + nophone)[:8]:
        print(f'   残留样本: {r.get("公司名稱","")[:40]!r} {r.get("電話","")}')

    # 2. 独立盲审关键词(交叉验证 ban_rules 是否漏)
    print('\n===== 2. 独立盲审禁行业命中(与ban_rules无关, 需人工判定真雷/误报) =====')
    blind_hits = defaultdict(list)
    for r in rows:
        name = r.get('公司名稱', '')
        for cat, pat in BLIND.items():
            m = re.search(pat, name, re.I)
            if m:
                blind_hits[cat].append((name, m.group(0), r.get('電話', '')))
    for cat in BLIND:
        hits = blind_hits.get(cat, [])
        print(f'  {cat:8} 命中 {len(hits):4}', end='')
        # 同时被 ban_rules 拦的应该是0(净件已过ban_rules), 这里全是漏网候选
        if hits:
            print('  样本:', [(n[:24], t) for n, t, _ in hits[:4]])
        else:
            print()

    # 3. 已知误伤族核对(这些应放行, 确认为实业)
    print('\n===== 3. 已知误伤族核对(应放行) =====')
    keep_hits = [(r.get('公司名稱', ''), r.get('電話', '')) for r in rows
                 if KEEP_SAMPLES.search(r.get('公司名稱', ''))]
    print(f'含误伤边缘词且当前放行 {len(keep_hits)} 条:')
    for n, p in keep_hits[:25]:
        print(f'   {n[:46]} | {p}')

    # 4. 同名多号宽松复查
    print('\n===== 4. 同名多号宽松复查(去空格/后缀/括号) =====')
    g = defaultdict(list)
    for r in rows:
        nk = name_norm(r.get('公司名稱', ''))
        if nk and len(nk) >= 3:
            g[nk].append((r.get('公司名稱', ''), phone8(r.get('電話', ''))))
    multi = {k: v for k, v in g.items() if len(v) > 1}
    print(f'宽松同名多号组 {len(multi)} | 涉及行 {sum(len(v) for v in multi.values())}')
    for k, v in list(multi.items())[:15]:
        print(f'   {k[:24]!r} -> {[(n[:20], p) for n, p in v[:4]]}')

    # 5. 分布
    print('\n===== 5. 类别/号段/邮箱域分布 =====')
    cats = Counter((r.get('類別') or '').strip() for r in rows)
    print('类别 top15:')
    for c, n in cats.most_common(15):
        print(f'   {n:5}  {c[:40]}')
    seg = Counter((phone8(r.get('電話', '')) or '?')[0] for r in rows)
    print('号段首位:', dict(sorted(seg.items())))
    maildom = Counter()
    no_mail = 0
    for r in rows:
        m = (r.get('郵箱') or '').strip()
        if not m:
            no_mail += 1
        elif '@' in m:
            maildom[m.split('@')[-1].lower()] += 1
    print(f'邮箱空 {no_mail} / 有 {len(rows)-no_mail} | 域 top8:', maildom.most_common(8))


if __name__ == '__main__':
    main()
