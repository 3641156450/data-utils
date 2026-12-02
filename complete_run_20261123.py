# -*- coding: utf-8 -*-
"""2026-11-23 xxxx: xxxxxxxxx 10000 xxxxxxx + xx xlsx(cleanxxxx).

xx: daily_grow_backup.py x 1 x SiteC xxxxx, openpyxl xxxxx \\x08
x IllegalCharacterError, CSV xxxxx(+10000) x xlsx xxx、xxxx。
xxxxx: xx(R1/R2/R3) -> xx(prune_rows, xx) -> append_rows([]) xx xlsx。
"""
import csv
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import daily_grow_backup as dgb  # noqa: E402

BASELINE = 42124   # xxxxxxxxxx


def log(msg):
    print(msg, flush=True)


def main():
    with open(dgb.BACKUP_CSV, encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    total = len(rows)
    log(f'[xx] xxx CSV xx {total} x, xxxxxx = {total - BASELINE}')
    assert total >= BASELINE, 'xxxxxx, dataxx, xx'
    added = rows[BASELINE:]

#
    removed = dgb.multi_round_review(added, log)
    if removed:
        n = dgb.prune_rows(removed, log)
        log(f'[xx] xxxx {n} x')
    else:
        log('[xx] xxxxxxxx, x 0')

#
    old, new = dgb.append_rows([])
    log(f'[xx] xlsx xxxx, xxx {old} -> {new} (csv/xlsx xxx)')

#
    from openpyxl import load_workbook
    wb = load_workbook(dgb.BACKUP_CSV.replace('.csv', '.xlsx'), read_only=True)
    ws = wb.active
    xlsx_rows = ws.max_row - 1  # xxx
    wb.close()
    log(f'[xx] xlsx datax = {xlsx_rows}, csv datax = {new}, xx = {xlsx_rows == new}')
    return 0 if xlsx_rows == new else 1


if __name__ == '__main__':
    sys.exit(main())
