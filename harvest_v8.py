# -*- coding: utf-8 -*-
"""第八批: 水喉洁具/洋服总会/金属制造/印艺/皮业/模具/制衣 等会员名录。
复用 v7 通用解析(table + blocks)。输出 data/harvest_v8_records.json
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harvest_v7 import parse_table, parse_blocks
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'data', 'harvest_v8_records.json')

SOURCES = [
    ('香港水喉洁具业商会', 'https://hkpswta.com/product-list.php', '五金建材', 'table'),
    ('香港洋服总会', 'https://www.hktahk.com/members-ch/', '服装制造', 'blocks'),
    ('香港金属制造业协会', 'http://www.hkmma.org.hk/co-list.php', '金属制造', 'blocks'),
    ('香港印艺学会', 'https://www.hkprinters.org', '印刷', 'blocks'),
    ('香港皮业商会', 'http://www.leatherassn.com/member_chi.php', '皮革', 'blocks'),
    ('香港模具协会', 'https://hkmdc.org.hk/tc/member_directory.php', '模具制造', 'blocks'),
    ('香港制衣业总商会', 'https://www.garment.org.hk', '服装制造', 'blocks'),
    ('香港表面处理学会', 'http://www.hksfs.org.hk/inf/28052/%E5%85%AC%E5%8F%B8%E6%9C%83%E5%93%A1?menuspath=28052', '表面处理', 'blocks'),
    ('香港傢俬装饰厂商总会', 'https://www.hkfa.hk/cms/catDetail/40143', '傢俬', 'blocks'),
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
            print(f'{name}: {len(rs)} 条')
            allr.extend(rs)
    tmp = OUT + '.tmp'
    json.dump(allr, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print('TOTAL', len(allr), '->', OUT)
