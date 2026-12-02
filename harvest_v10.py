# -*- coding: utf-8 -*-
"""第十批: 表厂商会hkwma / 玩具厂商会tmhk / hong-clothing会员页。
输出 data/harvest_v10_records.json
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harvest_v7 import parse_blocks, parse_table
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'harvest_v10_records.json')

SOURCES = [
    ('香港表厂商会', 'https://www.hkwma.org/4', '钟表制造', 'blocks'),
    ('香港表厂商会', 'https://www.hkwma.org/', '钟表制造', 'blocks'),
    ('香港玩具厂商会', 'https://www.tmhk.net/', '玩具制造', 'blocks'),
    ('香港玩具厂商会', 'https://www.tmhk.net/gc1-p/%E6%9C%83%E9%95%B7', '玩具制造', 'blocks'),
]

if __name__ == '__main__':
    allr = []
    def work(name, url, cat, kind):
        fn = parse_table if kind == 'table' else parse_blocks
        try:
            return name, fn(url, name, cat)
        except Exception:
            return name, []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(work, *s) for s in SOURCES]
        for f in as_completed(futs):
            name, rs = f.result()
            print(f'{name} {len(rs)}')
            allr.extend(rs)
    tmp = OUT + '.tmp'
    json.dump(allr, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print('TOTAL', len(allr), '->', OUT)
