# -*- coding: utf-8 -*-
"""对 1 万条交付件按上司 8 条规则全量复筛 + 留剔除原因, 供人工评审.
输入默认 ../交付候选_10000_20261202.xlsx; 不改动原文件.
输出:
  rescreen_kept_20261202.csv / .xlsx      干净件
  rescreen_removed_20261202.csv           剔除清单(每条含原因/命中词)
  stdout                                  分层统计
用法: python -X utf8 rescreen_delivery_20261202.py [--input XLSX] [--out-dir DIR]
"""
import argparse
import csv
import os
import re
import sys
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import ban_rules
import boss_rules  # 上司规则唯一权威源(8条原话/18禁源/25行表/口径常量)
from suppression_filter import build_suppression, phone8, namekey, load_known_sources, HISTORY, DATA
from phone_e164 import phone_status
from openpyxl import Workbook, load_workbook

DELIVER_60000 = os.path.join(DATA, 'hk_contacts_deliver_60000.csv')
BANNED_SITES = boss_rules.BANNED_SITES_18  # 单一权威源, 不再本地 hardcode
company_key = boss_rules.company_key       # 公司实体键(第2条)同源于权威模块
PHONE_RE = re.compile(r'^[+]?[0-9()\-\s]{7,20}$')
MAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def read_xlsx(path):
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    it = ws.values
    head = [str(h) for h in next(it)]
    rows = [dict(zip(head, ['' if v is None else str(v) for v in r])) for r in it]
    wb.close()
    return head, rows


def classify(row, seen_phone, seen_name, suppression):
    """按优先级返回 (原因, 命中词) 或 None(放行). 逐条只归一个原因."""
    name = row.get('公司名稱', '')
    phone = row.get('電話', '')
    mail = row.get('郵箱', '')
    link = row.get('來源鏈接', '')
    cat = row.get('類別', '')

    # 1. 电话必需(原话第2条)
    if not phone8(phone):
        return ('R3电话空', '')
    # 2. R1 禁行业/禁源(ban_rules 全规则, 含 18 站/邮箱域铁证/20261126/20261201)
    res = ban_rules.is_mine(name, mail, link, cat)
    if res:
        return ('R1禁行业/禁源', f'{res[0]} 命中[{res[1]}]')
    # 3. 18 站 URL 二次确认(即使 ban_rules 漏也拦)
    lk = link.lower()
    for site in BANNED_SITES:
        if site in lk:
            return ('R1禁源站', site)
    # 4. 抑制表: 已交付号(原话第7条)
    if phone8(phone) in suppression:
        return ('R2抑制表已交付号', phone8(phone))
    # 5. 同批同号
    if phone8(phone) in seen_phone:
        return ('R2同批同号', phone8(phone))
    # 6. 同名只留1(原话第2条: 同公司多号码/多分店算1条)
    #    用增强 company_key 去 Limited/Co/HK 后缀, 抓 "Panash Limited" vs "Panash" 变体
    nk = company_key(name)
    if nk and len(nk) >= 3 and nk in seen_name:
        return ('R2同名多号', nk)
    # 7. 电话格式 / E164 结构性无效
    if not PHONE_RE.match(phone):
        return ('R3电话格式', phone)
    ok, _, why = phone_status(phone)
    if not ok:
        return ('R3 E164结构性无效', why)
    # 8. 邮箱格式(有值才校验)
    if mail and not MAIL_RE.match(mail):
        return ('R3邮箱格式', mail)
    # 9. 上次揪出的垃圾行口径
    if re.search(r'https?://|www\.|\.com|\.hk', name, re.I):
        return ('R3名嵌网址', name[:40])
    if re.search(r'(?<!\d)\d{8}(?!\d)', name):
        return ('R3名含8位电话', name[:40])
    if len(name.strip()) < 2:
        return ('R3名字过短', name)
    return None


def write_csv(path, head, rows):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=head, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def write_xlsx(path, head, rows):
    wb = Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(head)
    for r in rows:
        ws.append([r.get(k, '') for k in head])
    ws.freeze_panes = 'A2'
    widths = {'公司名稱': 34, '電話': 16, '號碼類型': 12, '郵箱': 30,
              '數據源': 14, '來源鏈接': 46, '類別': 20}
    from openpyxl.utils import get_column_letter
    for i, k in enumerate(head, 1):
        ws.column_dimensions[get_column_letter(i)].width = widths.get(k, 16)
    wb.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', default=os.path.abspath(os.path.join(BASE, '..', '交付候选_10000_20261202.xlsx')))
    ap.add_argument('--out-dir', default=BASE)
    ap.add_argument('--history', default=HISTORY)
    args = ap.parse_args()

    # 规则完整性自检(上司8条/18禁源/25行表), 不过直接中止
    ok, issues = boss_rules.audit()
    if not ok:
        print('[规则自检失败] ' + '; '.join(issues))
        sys.exit(3)
    print('[规则自检] 全绿: 8条原话/18禁源/25行表/7口径')

    head, rows = read_xlsx(args.input)
    print(f'输入 {os.path.basename(args.input)}: {len(rows)} 行 | 列头 {head}')

    sup = build_suppression(args.history)
    print(f'抑制表: 明文 {len(sup.phones)} + 哈希 {len(sup.hashes)} 号')

    kept, removed = [], []
    seen_phone, seen_name = set(), set()
    reason_cnt = Counter()
    for r in rows:
        hit = classify(r, seen_phone, seen_name, sup)
        if hit:
            reason, token = hit
            removed.append({**r, '剔除原因': reason, '命中词': token})
            reason_cnt[reason] += 1
        else:
            kept.append(r)
            seen_phone.add(phone8(r.get('電話', '')))
            nk = company_key(r.get('公司名稱', ''))
            if nk and len(nk) >= 3:
                seen_name.add(nk)

    print('\n===== 分层剔除统计 =====')
    for reason, n in reason_cnt.most_common():
        print(f'  {n:5}  {reason}')
    print(f'  合计剔除 {len(removed)} | 净剩 {len(kept)}')

    # 源分布
    known = load_known_sources(DELIVER_60000)
    src = Counter((r.get('數據源') or '').strip() for r in kept)
    n_new = sum(n for s, n in src.items() if s not in known)
    print(f'\n===== 净件源分布: 新源 {n_new} / 老源 {len(kept)-n_new} =====')
    for s, c in src.most_common():
        print(f'  {"新源" if s not in known else "老源"} {c:6}  {s}')

    os.makedirs(args.out_dir, exist_ok=True)
    kept_csv = os.path.join(args.out_dir, 'rescreen_kept_20261202.csv')
    kept_xlsx = os.path.join(args.out_dir, 'rescreen_kept_20261202.xlsx')
    rm_csv = os.path.join(args.out_dir, 'rescreen_removed_20261202.csv')
    write_csv(kept_csv, head, kept)
    write_xlsx(kept_xlsx, head, kept)
    write_csv(rm_csv, head + ['剔除原因', '命中词'], removed)
    print(f'\n写出 {kept_csv} ({len(kept)})')
    print(f'写出 {kept_xlsx} ({len(kept)})')
    print(f'写出 {rm_csv} ({len(removed)})')


if __name__ == '__main__':
    main()
