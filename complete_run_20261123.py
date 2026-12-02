# -*- coding: utf-8 -*-
"""2026-11-23 崩溃收尾: 对本次运行已入库的 10000 条补跑终审三轮 + 重建 xlsx(清洗非法字符).

背景: daily_grow_backup.py 第 1 轮 Overture 存量入库时, openpyxl 遇名字前缀 \\x08
抛 IllegalCharacterError, CSV 已原子写入(+10000) 但 xlsx 未重建、终审未跑。
本脚本补齐: 终审(R1/R2/R3) -> 剔除(prune_rows, 若有) -> append_rows([]) 重建 xlsx。
"""
import csv
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)

import daily_grow_backup as dgb  # noqa: E402

BASELINE = 42124   # 本次运行前备用池行数


def log(msg):
    print(msg, flush=True)


def main():
    with open(dgb.BACKUP_CSV, encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    total = len(rows)
    log(f'[收尾] 备用池 CSV 现有 {total} 行, 本次运行新增 = {total - BASELINE}')
    assert total >= BASELINE, '行数少于基线, 数据异常, 中止'
    added = rows[BASELINE:]

    # 终审三轮 (R1 禁雷 / R2 查重 / R3 质量), 与主流程同引擎
    removed = dgb.multi_round_review(added, log)
    if removed:
        n = dgb.prune_rows(removed, log)
        log(f'[收尾] 终审剔除 {n} 条')
    else:
        log('[收尾] 终审三轮全部通过, 剔 0')

    # append_rows([]) 原子重建 csv+xlsx (读取时 _clean_row 清洗非法字符)
    old, new = dgb.append_rows([])
    log(f'[收尾] xlsx 重建完成, 备用池 {old} -> {new} (csv/xlsx 已对齐)')

    # 校验 xlsx 行数与 csv 一致
    from openpyxl import load_workbook
    wb = load_workbook(dgb.BACKUP_CSV.replace('.csv', '.xlsx'), read_only=True)
    ws = wb.active
    xlsx_rows = ws.max_row - 1  # 减表头
    wb.close()
    log(f'[校验] xlsx 数据行 = {xlsx_rows}, csv 数据行 = {new}, 一致 = {xlsx_rows == new}')
    return 0 if xlsx_rows == new else 1


if __name__ == '__main__':
    sys.exit(main())
