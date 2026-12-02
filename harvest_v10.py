# -*- coding: utf-8 -*-
"""xxx: xxchamberhkwma / xxxchambertmhk / hong-clothingxxx。
xx data/harvest_v10_records.json
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harvest_v7 import parse_blocks, parse_table
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'harvest_v10_records.json')

SOURCES = [
    ('the regionxxchamber', 'https://www.hkwma.org/4', 'xxmfg', 'blocks'),
    ('the regionxxchamber', 'https://www.hkwma.org/', 'xxmfg', 'blocks'),
    ('the regionxxxchamber', 'https://www.tmhk.net/', 'xxmfg', 'blocks'),
    ('the regionxxxchamber', 'https://www.tmhk.net/gc1-p/%E6%9C%83%E9%95%B7', 'xxmfg', 'blocks'),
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
