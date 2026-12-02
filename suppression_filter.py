# -*- coding: utf-8 -*-
"""抑制表过滤器(同行 suppression list 做法落地): 交付前对冲"已交付/客户已有"号码。

原理(外网同行 2026 标准做法):
  - suppression list 在建表前加载, 每个交付批次都套用, 而不是交付后事后撞重
  - 抑制表来源: ①已交付历史号(data/delivered_history.txt) ②客户提供的已有库(可选 --client-file)
  - 公司域名去重不适合本项目: 本库邮箱 62% 是 gmail/yahoo 免费域, 来源链接只有 4 个采集站,
    没有真实公司域名, 按域名去重会误伤 (已验证 2026-12-01)

用法:
  python -X utf8 suppression_filter.py --input data/hk_contacts_backup.csv --out data/clean_increment.csv
  python -X utf8 suppression_filter.py --input pool.csv --out clean.csv \
      --client-file 客户提供已有库.csv --max 10000
  # 作为模块: from suppression_filter import build_suppression, filter_rows
"""
import argparse
import csv
import hashlib
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
HISTORY = os.path.join(DATA, 'delivered_history.txt')
FIELDS = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']


def phone8(s):
    d = re.sub(r'\D', '', str(s or ''))
    return d[-8:] if len(d) >= 8 else ''


def namekey(s):
    """公司名归一键: 去标点/空格/大小写, 保留中英数字。
    上司规则第 2 条: 同一公司多号码/多分店只算 1 条 -> 同名键去重。"""
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', (s or '').lower())


def hash_phone(p, algo='sha256', salt='', fmt='digits8'):
    """按客户约定把电话8位哈希(clean-room 种子比对用)。

    fmt: digits8=仅8位(默认) / prefix852=852前缀 / raw=原号(需客户同规则)
    """
    if fmt == 'prefix852':
        norm = '852' + p
    elif fmt == 'raw':
        norm = p
    else:
        norm = p
    try:
        return hashlib.new(algo, (salt + norm).encode('utf-8')).hexdigest()
    except ValueError:
        raise ValueError(f'不支持的哈希算法: {algo} (用 sha256/md5/sha1)')


class Suppression:
    """抑制表: 明文号 + 客户哈希清单(clean-room, 客户不暴露明文)。

    `p in suppression` 对两类都生效; len() 返回两类总量。
    """
    def __init__(self, phones=(), hashes=(), algo='sha256', salt='', fmt='digits8'):
        self.phones = set(phones)
        self.hashes = set(h.lower() for h in hashes)
        self.algo, self.salt, self.fmt = algo, salt, fmt

    def __contains__(self, p):
        if p in self.phones:
            return True
        if self.hashes:
            return hash_phone(p, self.algo, self.salt, self.fmt) in self.hashes
        return False

    def __len__(self):
        return len(self.phones) + len(self.hashes)


def build_suppression(history_path=HISTORY, client_files=(), hash_files=(),
                      hash_algo='sha256', hash_salt='', hash_fmt='digits8'):
    """读已交付历史 + 客户明文库 + 客户哈希库 -> Suppression 对象"""
    phones = set()
    for path in [history_path] + list(client_files):
        if not path or not os.path.exists(path):
            continue
        with open(path, encoding='utf-8-sig', errors='ignore') as f:
            if path.lower().endswith(('.csv', '.tsv')):
                for row in csv.DictReader(f):
                    for key in ('電話', '电话', 'Phone', 'phone', 'tel', 'Tel'):
                        if key in row:
                            p = phone8(row[key])
                            if p:
                                phones.add(p)
                            break
            else:
                for line in f:
                    p = phone8(line)
                    if p:
                        phones.add(p)
    hashes = set()
    for path in hash_files:
        if not path or not os.path.exists(path):
            continue
        with open(path, encoding='utf-8', errors='ignore') as f:
            for line in f:
                h = line.strip().lower()
                # 兼容 CSV 单列 / hash,备注 / hash:备注
                h = re.split(r'[,:\t]', h)[0].strip()
                if re.fullmatch(r'[0-9a-f]{32,64}', h):
                    hashes.add(h)
    return Suppression(phones, hashes, hash_algo, hash_salt, hash_fmt)


def filter_rows(rows, suppression, max_rows=None, log=None, dedup_company=True,
                require_new_source=False, known_sources=()):
    """按抑制表过滤; 返回 (干净行, 剔除数)。

    去重三层(上司规则 第2条/第7条):
      1. 抑制表: 已交付号/客户已有号(电话尾8位) -> 剔
      2. 电话内部去重: 同批同号 -> 剔
      3. 公司实体去重(dedup_company=True): 同名键只留 1 条, 分店多号只算 1 条 -> 剔
    新源校验(require_new_source=True): 数据源命中 known_sources(已交付过的老源) -> 剔,
      保证交付件来自未提交过的新数据源(上司规则第7条)。
    """
    kept, dropped = [], 0
    drop_dup_phone = drop_dup_company = drop_old_source = 0
    seen_phone, seen_name = set(), set()
    known = set(known_sources)
    for row in rows:
        p = phone8(row.get('電話', ''))
        if not p or p in suppression or p in seen_phone:
            dropped += 1
            drop_dup_phone += 1
            continue
        nk = namekey(row.get('公司名稱', ''))
        if dedup_company and nk and nk in seen_name:
            dropped += 1
            drop_dup_company += 1
            continue
        src = (row.get('數據源') or '').strip()
        if require_new_source and known and src in known:
            dropped += 1
            drop_old_source += 1
            continue
        seen_phone.add(p)
        if nk:
            seen_name.add(nk)
        kept.append(row)
        if max_rows and len(kept) >= max_rows:
            break
    if log:
        log(f'[抑制表] 输入 {len(rows)} 行 -> 剔 {dropped} '
            f'(已交付/客户号+同号 {drop_dup_phone} / 同名多号 {drop_dup_company} / 老源 {drop_old_source}) -> 净 {len(kept)}')
    return kept, dropped


def load_known_sources(path):
    """从已交付 CSV 读出「已提交过的数据源」集合(上司规则第7条: 要新数据源)。"""
    if not path or not os.path.exists(path):
        return set()
    with open(path, encoding='utf-8-sig', errors='ignore') as f:
        return set((r.get('數據源') or '').strip() for r in csv.DictReader(f)
                   if (r.get('數據源') or '').strip())


def main():
    ap = argparse.ArgumentParser(description='交付前抑制表过滤(剔已交付/客户已有号 + 同名多号 + 老源)')
    ap.add_argument('--input', required=True, help='待过滤 CSV(备用池或增量池)')
    ap.add_argument('--out', required=True, help='输出干净 CSV')
    ap.add_argument('--client-file', action='append', default=[], help='客户已有库 CSV(可多次), 电话列名 電話/Phone/tel')
    ap.add_argument('--client-hash', action='append', default=[], help='客户哈希库(可多次), 明文不落盘; 一行一个 sha256/md5 哈希')
    ap.add_argument('--hash-algo', default='sha256', choices=['sha256', 'md5', 'sha1'], help='客户哈希算法, 默认 sha256')
    ap.add_argument('--hash-salt', default='', help='客户哈希加盐(如有约定)')
    ap.add_argument('--hash-fmt', default='digits8', choices=['digits8', 'prefix852', 'raw'], help='客户哈希前号码规范化, 默认 digits8')
    ap.add_argument('--history', default=HISTORY, help='已交付号历史 txt, 默认 data/delivered_history.txt')
    ap.add_argument('--max', type=int, default=0, help='最多输出行数, 0=不限')
    ap.add_argument('--no-dedup-company', action='store_true', help='关闭同名多号去重(默认开: 同公司多号/分店只算1条)')
    ap.add_argument('--require-new-source', action='store_true', help='只保留未提交过的新数据源(老源整源剔除)')
    ap.add_argument('--known-source-file', default=os.path.join(DATA, 'hk_contacts_deliver_60000.csv'),
                    help='已交付源清单来源 CSV, 默认 data/hk_contacts_deliver_60000.csv')
    args = ap.parse_args()

    sup = build_suppression(args.history, args.client_file, args.client_hash,
                            args.hash_algo, args.hash_salt, args.hash_fmt)
    known = load_known_sources(args.known_source_file) if args.require_new_source else ()
    if args.require_new_source:
        print(f'[新源校验] 已交付过的老源 {len(known)} 个: {sorted(known)}')
    with open(args.input, encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    kept, dropped = filter_rows(rows, sup, args.max or None,
                                log=lambda s: print(s),
                                dedup_company=not args.no_dedup_company,
                                require_new_source=args.require_new_source,
                                known_sources=known)
    # 源分布核对(上司规则第7条: 交付件须来自新源, 打印占比供对账)
    from collections import Counter
    src_counts = Counter((r.get('數據源') or '').strip() or '(空)' for r in kept)
    print('[源分布] 交付件数据源占比:')
    for src, n in src_counts.most_common():
        tag = '老源(已提交)' if src in known else '新源'
        print(f'  {tag:12} {n:6}  {n/len(kept)*100 if kept else 0:5.1f}%  {src}')
    tmp = args.out + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys() if rows else FIELDS)
        w.writeheader()
        w.writerows(kept)
    os.replace(tmp, args.out)
    print(f'写出 -> {args.out} ({len(kept)} 行)')


if __name__ == '__main__':
    sys.exit(main())
