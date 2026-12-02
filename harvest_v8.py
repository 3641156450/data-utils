# -*- coding: utf-8 -*-
"""xxx: xxxx/xxxx/xxmfg/xx/xx/xx/xx xxxxx。
xx v7 xxxx(table + blocks)。xx data/harvest_v8_records.json
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harvest_v7 import parse_table, parse_blocks
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'harvest_v8_records.json')

SOURCES = [
    ('the regionxxxxxchamber', 'https://hkpswta.com/product-list.php', 'xxxx', 'table'),
    ('the regionxxxx', 'https://www.hktahk.com/members-ch/', 'xxmfg', 'blocks'),
    ('the regionxxmfgxassociation', 'http://www.hkmma.org.example/co-list.php', 'xxmfg', 'blocks'),
    ('the regionxxxx', 'https://www.hkprinters.org', 'xx', 'blocks'),
    ('the regionxxchamber', 'http://www.leatherassn.com/member_chi.php', 'xx', 'blocks'),
    ('the regionxxassociation', 'https://hkmdc.org.example/tc/member_directory.php', 'xxmfg', 'blocks'),
    ('the regionxxxxchamber', 'https://www.garment.org.example', 'xxmfg', 'blocks'),
    ('the regionxxxxxx', 'http://www.hksfs.org.example/inf/28052/%E5%85%AC%E5%8F%B8%E6%9C%83%E5%93%A1?menuspath=28052', 'xxxx', 'blocks'),
    ('the regionxxxxxxxx', 'https://www.hkfa.rg/cms/catDetail/40143', 'xx', 'blocks'),
]

if __name__ == '__main__':
    allr = []
    def work(name, url, cat, kind):
        fn = parse_table if kind == 'table' else parse_blocks
        try:
            return name, fn(url, name, cat)
        except Exception:
            return name, []
    with ThreadPoolExecutor(max_workers=9) as ex:
        futs = [ex.submit(work, *s) for s in SOURCES]
        for f in as_completed(futs):
            name, rs = f.result()
            print(f'{name}: {len(rs)} x')
            allr.extend(rs)
    tmp = OUT + '.tmp'
    json.dump(allr, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print('TOTAL', len(allr), '->', OUT)
