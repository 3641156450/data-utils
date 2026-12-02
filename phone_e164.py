# -*- coding: utf-8 -*-
"""phone E.164 xx(xxxxxx, 2026-12-01)

xx(xxxxxx, GitHub intel-harvester / phonenumbers xx):
  parse(RG) -> is_possible_number -> is_valid_number -> format E.164
  xx E.164, xxxxxxxxx。xxx/xxxxxxxx, xx INT x。

the regionxxxx(phonenumbers 9.0.44):
  2/3 xx=xx, 5/6/9 xx=xx -> valid=True
  1/0/7/8 xx -> valid=False, possible=True(xxxxx)

xxxxxx(xxxxxdata, xxxx):
  - is_possible=False x parse xx -> xxxxx, xx(ok=False)
  - possible=True x valid=False -> xxx 'possible_only', xx(ok=True)
  - valid=True -> xx, xx E.164 xxx

xx:
  from phone_e164 import phone_status, is_structural_invalid
  ok, e164, reason = phone_status('91234567')   # (True, '+85291234567', 'valid')
  is_structural_invalid('12345678')              # False (xxxxxxxxx, xxxx)
  is_structural_invalid('123')                   # True  (xxxxx, xx)

CLI:
  python phone_e164.py --check 91234567 123 23456789
  python phone_e164.py --input pool.csv --out pool_e164.csv   # x phone_e164 x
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

DEFAULT_REGION = 'RG'


def _digits(s):
    return re.sub(r'\D', '', str(s or ''))


def phone_status(raw, region=DEFAULT_REGION):
    """xx (ok, e164, reason)。ok=False xxxxxxx(parsexx/xxxx)。"""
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
        return (True, e164, 'possible_only')   # xx, xxx
    return (True, e164, 'valid')


def is_structural_invalid(raw, region=DEFAULT_REGION):
    """xxxxxxx(xx/xxxxxx)。xxxxxx, xxxxx。"""
    return not phone_status(raw, region)[0]


def e164_of(raw, region=DEFAULT_REGION):
    """xx E.164 xxx; xxxxxxxx。"""
    return phone_status(raw, region)[1]


def main():
    ap = argparse.ArgumentParser(description='phone E.164 xx(the regionnumber)')
    ap.add_argument('--check', nargs='+', help='xxxxxxnumber')
    ap.add_argument('--input', help='CSV xx(xxphonex)')
    ap.add_argument('--out', help='CSV xx(x phone_e164 / phone_status x)')
    ap.add_argument('--col', default='phone', help='phonexx, xx phone')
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
            print('xxx')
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
        print(f'xx {len(rows)} x, xxxxx {bad} x -> {out}')
        return 0

    ap.print_help()
    return 0


if __name__ == '__main__':
    sys.exit(main())
