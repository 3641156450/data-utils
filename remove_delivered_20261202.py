# -*- coding: utf-8 -*-
"""
把 20261202_10000 交付件里的号码从备用池剔除, 并登记进抑制表防回流。

安全设计(用户硬规则): 先备份 -> 临时文件+原子替换 -> 校验 -> 再写抑制表。
幂等: 重复跑不会再删(号码已从池中消失), 抑制表按集合去重追加。

用法:
    python -X utf8 remove_delivered_20261202.py
"""
import csv
import os
import re
import shutil
import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
DATA = os.path.join(BASE, 'data')
DELIV = os.path.join(ROOT, '20261202_10000.csv')
POOL = os.path.join(DATA, 'hk_contacts_backup.csv')
HIST = os.path.join(DATA, 'delivered_history.txt')
FIELDS = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']


def phone8(s):
    d = re.sub(r'\D', '', str(s or ''))
    return d[-8:] if len(d) >= 8 else ''


def main():
    # 1. 交付号集合
    with open(DELIV, encoding='utf-8-sig') as f:
        dset = set(phone8(r['電話']) for r in csv.DictReader(f))
    dset.discard('')
    print(f'[读] 交付件号码尾8唯一 {len(dset)} 个')

    # 2. 备份备用池(带时间戳, 不覆盖已有)
    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    bak = os.path.join(BASE, 'backup', f'hk_contacts_backup_pre_remove_{ts}.csv')
    os.makedirs(os.path.dirname(bak), exist_ok=True)
    shutil.copy2(POOL, bak)
    print(f'[备份] {bak}')

    # 3. 读备用池, 剔除交付号
    with open(POOL, encoding='utf-8-sig', newline='') as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames or FIELDS
        rows = list(rd)
    kept = [r for r in rows if phone8(r.get('電話', '')) not in dset]
    removed = len(rows) - len(kept)
    print(f'[剔] 备用池 {len(rows)} -> {len(kept)} (剔 {removed})')

    # 4. 临时文件 + 原子替换
    tmp = POOL + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        wr = csv.DictWriter(f, fieldnames=fields)
        wr.writeheader()
        wr.writerows(kept)
    os.replace(tmp, POOL)
    print(f'[写] 原子替换完成 -> {POOL}')

    # 5. 校验: 交付号交集必须为 0
    with open(POOL, encoding='utf-8-sig') as f:
        pset = set(phone8(r.get('電話', '')) for r in csv.DictReader(f))
    inter = dset & pset
    print(f'[校验] 交付号仍留在备用池: {len(inter)}')
    if inter:
        raise SystemExit('校验失败: 仍有交付号残留, 请检查!')

    # 6. 抑制表登记(集合去重追加)
    if os.path.exists(HIST):
        hist = set(x.strip() for x in open(HIST, encoding='utf-8') if x.strip())
    else:
        hist = set()
    before = len(hist)
    hist |= dset
    added = len(hist) - before
    tmp_h = HIST + '.tmp'
    with open(tmp_h, 'w', encoding='utf-8') as f:
        f.write('\n'.join(sorted(hist)) + '\n')
    os.replace(tmp_h, HIST)
    print(f'[抑制表] {before} -> {len(hist)} (新增登记 {added}, 这批号以后自动撞重拦下)')

    print('[完成] 交付号已从备用池剔除并进抑制表, 备份可回滚。')


if __name__ == '__main__':
    main()
