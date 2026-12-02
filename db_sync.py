# -*- coding: utf-8 -*-
"""
db_sync.py — xxxx/xx CSV xxxxx D x SQLite datax

datax: <DB_DIR>\\contacts_data.db (SQLite xxx, xxxxx)
x:
  backup_pool  xxx(xxxxxxxxxx), x xsourcexx xxxx
  main_10000   xxxx(xxxxx), x xsourcexx xxxx
  sync_log     xxxxxx(xx/xsource/xxx/xxx)

xx:
  - xx: xxxxxxx, INSERT OR IGNORE xxxxx
  - xxx: phone8(phonex8x) / namekey(companyxx) / category, xxxxxx
  - xx: xxxxx, xxxxxxdata
  - CSV xxxsourcex: dataxxxxxxxxxxxxxxx

xx:
  python db_sync.py                     # xxxxx+xxx D xx
  python db_sync.py --stats             # xxxxxxxxx
  python db_sync.py --only backup       # xxxxxx
  python db_sync.py --db E:\\x.db       # xxxxxx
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
BACKUP_CSV = os.path.join(DATA, 'rg_contacts_backup.csv')
MAIN_CSV = os.path.join(DATA, 'rg_contacts_main10000.csv')
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']


def phone8(s):
    d = re.sub(r'\D', '', s or '')
    return d[-8:] if len(d) >= 8 else d


def namekey(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', (s or '').lower())


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding='utf-8-sig') as f:
        return [r for r in csv.DictReader(f) if (r.get('companyxx') or '').strip()]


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
        link = (r.get('xsourcexx') or '').strip()
        company = (r.get('companyxx') or '').strip()
        if not link or not company:
            continue
        cur.execute(f'INSERT OR IGNORE INTO {table} '
                    '(company, phone, phone_type, email, source, link, category, phone8, namekey) '
                    'VALUES (?,?,?,?,?,?,?,?,?)',
                    (company, r.get('phone', ''), r.get('numberxx', ''), (r.get('email') or '').strip().lower(),
                     r.get('datasource', ''), link, r.get('xx', ''),
                     phone8(r.get('phone', '')), namekey(company)))
        inserted += cur.rowcount
    total = cur.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
    con.commit()
    pruned = 0
    if prune:
        links = [(r.get('xsourcexx') or '').strip() for r in rows]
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
    print('--- xxxx ---')
    for table in ('backup_pool', 'main_10000'):
        total = cur.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
        with_email = cur.execute(f"SELECT COUNT(*) FROM {table} WHERE email != ''").fetchone()[0]
        print(f'{table}: {total} x | xemail {with_email}')
    print('xxx(xxx):')
    for cat, n in cur.execute("SELECT category, COUNT(*) FROM backup_pool GROUP BY category "
                              'ORDER BY COUNT(*) DESC'):
        print(f'  {cat}: {n}')
    print('xxxx:')
    for ts, tg, ins, tot in cur.execute('SELECT ts, target, inserted, total_in_db FROM sync_log '
                                        'ORDER BY id DESC LIMIT 6'):
        print(f'  {ts} {tg}: +{ins} -> {tot}')


def main():
    ap = argparse.ArgumentParser(description='CSV -> SQLite xxxx')
    ap.add_argument('--db', default=r'<DB_DIR>\contacts_data.db', help='dataxxxxx')
    ap.add_argument('--only', choices=['backup', 'main'], help='xxxxxxxx')
    ap.add_argument('--prune', action='store_true', help='xxxxxxx CSV xxx(xxxx)')
    ap.add_argument('--stats', action='store_true', help='xxxxxxx')
    args = ap.parse_args()

    os.makedirs(os.path.dirname(args.db) or '.', exist_ok=True)
    con = sqlite3.connect(args.db)
    try:
        ensure_schema(con)
        if args.only != 'main':
            n, ins, tot, pr = sync_one(con, 'backup_pool', BACKUP_CSV, prune=args.prune)
            print(f'[backup_pool] CSV {n} x -> xx {ins} -> xx {tot}'
                  + (f' (xx {pr} xxxx)' if pr else ''))
        if args.only != 'backup':
            n, ins, tot, pr = sync_one(con, 'main_10000', MAIN_CSV, prune=args.prune)
            print(f'[main_10000] CSV {n} x -> xx {ins} -> xx {tot}'
                  + (f' (xx {pr} xxxx)' if pr else ''))
        if args.stats:
            print_stats(con)
    finally:
        con.close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
