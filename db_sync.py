# -*- coding: utf-8 -*-
"""
db_sync.py — 把备用池/主表 CSV 幂等同步进 D 盘 SQLite 数据库

数据库: <DB_DIR>\\hk_contacts.db (SQLite 单文件, 免费零部署)
表:
  backup_pool  备用池(每日任务自动增量灌入), 以 来源链接 为唯一键
  main_10000   主表快照(只读对照用), 以 来源链接 为唯一键
  sync_log     每次同步记录(时间/来源/插入数/总行数)

特性:
  - 幂等: 重复跑不会插重, INSERT OR IGNORE 按链接去重
  - 带索引: phone8(电话尾8位) / namekey(公司名键) / category, 随手查询都快
  - 原子: 单事务写入, 中断不留半截数据
  - CSV 是唯一源头: 数据改动后重跑本脚本即可修正库内容

用法:
  python db_sync.py                     # 同步备用池+主表到 D 盘库
  python db_sync.py --stats             # 同步后打印库内统计
  python db_sync.py --only backup       # 只同步备用池
  python db_sync.py --db E:\\x.db       # 自定义库路径
"""
import argparse
import csv
import datetime
import os
import re
import sqlite3
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
BACKUP_CSV = os.path.join(DATA, 'hk_contacts_backup.csv')
MAIN_CSV = os.path.join(DATA, 'hk_contacts_main10000.csv')
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']


def phone8(s):
    d = re.sub(r'\D', '', s or '')
    return d[-8:] if len(d) >= 8 else d


def namekey(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', (s or '').lower())


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8-sig') as f:
        return [r for r in csv.DictReader(f) if (r.get('公司名稱') or '').strip()]


def ensure_schema(con):
    cur = con.cursor()
    for table in ('backup_pool', 'main_10000'):
        cur.execute(f'''
            CREATE TABLE IF NOT EXISTS {table} (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL,
                phone TEXT,
                phone_type TEXT,
                email TEXT,
                source TEXT,
                link TEXT UNIQUE,
                category TEXT,
                phone8 TEXT,
                namekey TEXT,
                added_at TEXT DEFAULT (datetime('now','localtime'))
            )''')
    cur.execute('''CREATE TABLE IF NOT EXISTS sync_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT, target TEXT, rows_in_csv INTEGER,
                inserted INTEGER, total_in_db INTEGER)''')
    for table in ('backup_pool', 'main_10000'):
        cur.execute(f'CREATE INDEX IF NOT EXISTS idx_{table}_phone8 ON {table}(phone8)')
        cur.execute(f'CREATE INDEX IF NOT EXISTS idx_{table}_namekey ON {table}(namekey)')
        cur.execute(f'CREATE INDEX IF NOT EXISTS idx_{table}_cat ON {table}(category)')
    con.commit()


def sync_one(con, table, csv_path, prune=False):
    rows = read_csv(csv_path)
    cur = con.cursor()
    inserted = 0
    for r in rows:
        link = (r.get('來源鏈接') or '').strip()
        company = (r.get('公司名稱') or '').strip()
        if not link or not company:
            continue
        cur.execute(f'INSERT OR IGNORE INTO {table} '
                    '(company, phone, phone_type, email, source, link, category, phone8, namekey) '
                    'VALUES (?,?,?,?,?,?,?,?,?)',
                    (company, r.get('電話', ''), r.get('號碼類型', ''), (r.get('郵箱') or '').strip().lower(),
                     r.get('數據源', ''), link, r.get('類別', ''),
                     phone8(r.get('電話', '')), namekey(company)))
        inserted += cur.rowcount
    total = cur.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
    con.commit()
    pruned = 0
    if prune:
        links = [(r.get('來源鏈接') or '').strip() for r in rows]
        cur.execute('DROP TABLE IF EXISTS _csv_links')
        cur.execute('CREATE TEMP TABLE _csv_links (link TEXT UNIQUE)')
        cur.executemany('INSERT OR IGNORE INTO _csv_links VALUES (?)', [(l,) for l in links if l])
        cur.execute(f'DELETE FROM {table} WHERE link NOT IN (SELECT link FROM _csv_links)')
        pruned = cur.rowcount
        total = cur.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
        con.commit()
    cur.execute('INSERT INTO sync_log (ts, target, rows_in_csv, inserted, total_in_db) '
                'VALUES (?,?,?,?,?)',
                (datetime.datetime.now().isoformat(timespec='seconds'), table,
                 len(rows), inserted, total))
    con.commit()
    return len(rows), inserted, total, pruned


def print_stats(con):
    cur = con.cursor()
    print('--- 库内统计 ---')
    for table in ('backup_pool', 'main_10000'):
        total = cur.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
        with_email = cur.execute(f"SELECT COUNT(*) FROM {table} WHERE email != ''").fetchone()[0]
        print(f'{table}: {total} 条 | 带邮箱 {with_email}')
    print('按類別(备用池):')
    for cat, n in cur.execute("SELECT category, COUNT(*) FROM backup_pool GROUP BY category "
                              'ORDER BY COUNT(*) DESC'):
        print(f'  {cat}: {n}')
    print('最近同步:')
    for ts, tg, ins, tot in cur.execute('SELECT ts, target, inserted, total_in_db FROM sync_log '
                                        'ORDER BY id DESC LIMIT 6'):
        print(f'  {ts} {tg}: +{ins} -> {tot}')


def main():
    ap = argparse.ArgumentParser(description='CSV -> SQLite 幂等同步')
    ap.add_argument('--db', default=r'<DB_DIR>\hk_contacts.db', help='数据库文件路径')
    ap.add_argument('--only', choices=['backup', 'main'], help='只同步其中一张表')
    ap.add_argument('--prune', action='store_true', help='删除库中已不在 CSV 里的行(镜像删除)')
    ap.add_argument('--stats', action='store_true', help='同步后打印统计')
    args = ap.parse_args()

    os.makedirs(os.path.dirname(args.db) or '.', exist_ok=True)
    con = sqlite3.connect(args.db)
    try:
        ensure_schema(con)
        if args.only != 'main':
            n, ins, tot, pr = sync_one(con, 'backup_pool', BACKUP_CSV, prune=args.prune)
            print(f'[backup_pool] CSV {n} 行 -> 插入 {ins} -> 库内 {tot}'
                  + (f' (清理 {pr} 条孤儿行)' if pr else ''))
        if args.only != 'backup':
            n, ins, tot, pr = sync_one(con, 'main_10000', MAIN_CSV, prune=args.prune)
            print(f'[main_10000] CSV {n} 行 -> 插入 {ins} -> 库内 {tot}'
                  + (f' (清理 {pr} 条孤儿行)' if pr else ''))
        if args.stats:
            print_stats(con)
    finally:
        con.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
