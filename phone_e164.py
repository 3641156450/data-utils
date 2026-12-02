# -*- coding: utf-8 -*-
"""电话 E.164 校验(同行经验固化, 2026-12-01)

原理(同行标准做法, GitHub intel-harvester / phonenumbers 官方):
  parse(HK) -> is_possible_number -> is_valid_number -> format E.164
  存储 E.164, 展示可保留原始写法。前导零/国家码交给库处理, 不用 INT 存。

香港号段实测(phonenumbers 9.0.44):
  2/3 开头=固话, 5/6/9 开头=手机 -> valid=True
  1/0/7/8 开头 -> valid=False, possible=True(号段不存在)

双轨安全策略(保护已全绿数据, 绝不误伤):
  - is_possible=False 或 parse 失败 -> 结构性无效, 剔除(ok=False)
  - possible=True 但 valid=False -> 仅标记 'possible_only', 放行(ok=True)
  - valid=True -> 放行, 返回 E.164 规范号

用法:
  from phone_e164 import phone_status, is_structural_invalid
  ok, e164, reason = phone_status('91234567')   # (True, '+85291234567', 'valid')
  is_structural_invalid('12345678')              # False (号段不存在但长度对, 放行标记)
  is_structural_invalid('123')                   # True  (长度都不对, 剔除)

CLI:
  python phone_e164.py --check 91234567 123 23456789
  python phone_e164.py --input pool.csv --out pool_e164.csv   # 加 phone_e164 列
"""
import argparse
import csv
import os
import re
import sys

try:
    import phonenumbers as pn
    HAS_PN = True
except ImportError:
    pn = None
    HAS_PN = False

DEFAULT_REGION = 'HK'


def _digits(s):
    return re.sub(r'\D', '', str(s or ''))


def phone_status(raw, region=DEFAULT_REGION):
    """返回 (ok, e164, reason)。ok=False 仅当结构性无效(parse失败/不可能号)。"""
    if not HAS_PN:
        d = _digits(raw)
        return (bool(re.fullmatch(r'(?:852)?[2-9]\d{7}', d)), '', 'no_phonenumbers')
    try:
        n = pn.parse(str(raw or '').strip(), region)
    except Exception:
        return (False, '', 'parse_fail')
    if not pn.is_possible_number(n):
        return (False, '', 'impossible')
    e164 = pn.format_number(n, pn.PhoneNumberFormat.E164)
    if not pn.is_valid_number(n):
        return (True, e164, 'possible_only')   # 放行, 只标记
    return (True, e164, 'valid')


def is_structural_invalid(raw, region=DEFAULT_REGION):
    """只判结构性无效(长度/号段都不可能)。供终审剔除用, 误伤面最小。"""
    return not phone_status(raw, region)[0]


def e164_of(raw, region=DEFAULT_REGION):
    """返回 E.164 规范号; 无法解析返回空串。"""
    return phone_status(raw, region)[1]


def main():
    ap = argparse.ArgumentParser(description='电话 E.164 校验(香港号码)')
    ap.add_argument('--check', nargs='+', help='直接校验若干号码')
    ap.add_argument('--input', help='CSV 输入(需有电话列)')
    ap.add_argument('--out', help='CSV 输出(加 phone_e164 / phone_status 列)')
    ap.add_argument('--col', default='電話', help='电话列名, 默认 電話')
    args = ap.parse_args()

    if args.check:
        for x in args.check:
            ok, e164, why = phone_status(x)
            print(f'{x:20} ok={ok!s:5} e164={e164:16} reason={why}')
        return 0

    if args.input:
        with open(args.input, encoding='utf-8-sig') as f:
            rows = list(csv.DictReader(f))
        if not rows:
            print('空输入')
            return 0
        cols = list(rows[0].keys())
        bad = 0
        for r in rows:
            ok, e164, why = phone_status(r.get(args.col, ''))
            r['phone_e164'] = e164
            r['phone_status'] = why if ok else 'INVALID_' + why
            if not ok:
                bad += 1
        out = args.out or (args.input + '.e164.csv')
        tmp = out + '.tmp'
        with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=cols + ['phone_e164', 'phone_status'])
            w.writeheader()
            w.writerows(rows)
        os.replace(tmp, out)
        print(f'校验 {len(rows)} 行, 结构性无效 {bad} 行 -> {out}')
        return 0

    ap.print_help()
    return 0


if __name__ == '__main__':
    sys.exit(main())
