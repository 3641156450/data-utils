# -*- coding: utf-8 -*-
"""xxxxxxx: supervisorx'xxxxxclean' -> xxx/email/xxxx, xxxx+xx"""
import csv
import re
import collections

SRC = 'data/rg_contacts_deliver_60000.csv'

PATS = {
    'medicalclinicdentistpharmacy': r'clinic|clinic|dentist|dentist|xmed|xmed|xmed|xx|pharmacy|pharmacy|medx|medx|checkup|checkup|xxx|xxx|xxx|xmed|xx|xxhospital|xxhospital|xxxx|xxxx|xx|xx|medaffairs|xx|xxxx|xx|xx|xx|xx|xx|xxxx',
    'educationxxtrainingxx': r'xx|xx|kindergarten|kindergarten|xxx|xxx|xx|xx|training|training|education|college|college|university|university|school|school|xx|xx|xx|xxcollege|xxcollege|xx|xx|xx|xx|xx|xx|xx|xxschool',
    'financeinsurancesecuritiesxx': r'insurance|insurance|securities|securities|bank|bank|xx|financeco|financeco|investment|investment|credit|credit|fund|xxxx|xxxx|finance|wealth|wealth|accountant|accountant|xx|xx|xaffairs|xx|xx|xx|xx|xx|xaffairsxx|xxxx',
    'lawlawyerxxcourt': r'lawyer|lawyer|xlawyer|xlawyer|law|court|court|xx|xx|xx|xx|xx|justice|xaffairs|xx|case',
    'governmentxxxxx': r'xxx|xxx|government|civilaffairs|xx|xx|xx|xx|xaffairsx|taxdept|xx|customs|xx|healthdept|healthdept|xxxx|xxxx|legco|legco|councillor|councillor|xxx|xxx|xaffairs|xx|xxx|xxx|xxx',
    'associationchamberxxfundx': r'association|association|chamber|chamber|xx|xx|fundx|fundx|xx|xx|xxx|xxx|xxx|xxx|xx|xx|xxx|xxx|xxx|xxx|xx|xx|xx|xxx',
    'religionchurchtemplexx': r'church|church|church|temple|temple|x|x|xx|xx|xx|xx|xx|xxx|xxx|xx|xx|xx|xx|xxx|xx|xx|xx|xx|xx',
    'funeralxxxx': r'xx|xx|funeral|funeral|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|funeral|cemetery',
    'xxxxxxx': r'7-11|7-ELEVEN|xxx|xx|xx|xxx|xx|xx|AEON|IKEA|xx|xxx|xxx|xxx|KFC|xxx|STARBUCKS|xxx|xxx|UNIQLO|xx|xx|MUJI|xxx|xxx|xxx|xxx|xxx|xxx',
    'realestatexxxx': r'realestate|realestate|xx|xx|xx|xx|xxxx|xx|xx|xx|xxx|xxx|xx|xx|xx|xx',
    'mediaxxxxx': r'xx|xx|xxx|xxx|xx|xx|media|media|xx|xx|xxx|xx|xx|xx|xx|xx|xx',
    'xxxxxxxx': r'xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xxcompany|xcompany|xx|xx|xx|xx|parking|parking|xx|xx',
    'medxxxmedicalxx': r'med|med|x|x|xx|xx|xx|xx|xx|xx|xx|xxx|xxx|xxx|xx|xx|xxx|xx|xx|xxxx|xxxx|xxx|xxx',
}


def main():
    with open(SRC, encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    print(f'xx {len(rows)} x')
    for field in ('companyxx', 'email', 'xsourcexx'):
        print(f'\n===== xx: {field} =====')
        for tag, pat in PATS.items():
            rx = re.compile(pat, re.I)
            hit = [r for r in rows if rx.search(r.get(field, '') or '')]
            if not hit:
                continue
            names = [r['companyxx'][:24] for r in hit[:3]]
            print(f'{tag:20} {len(hit):>5}  {names}')
#
    rx_all = re.compile('|'.join(f'(?:{p})' for p in PATS.values()), re.I)
    hit_all = [r for r in rows if rx_all.search(r.get('companyxx', '') or '')]
    print(f'\nxxxxxx(xxx): {len(hit_all)}')
    c = collections.Counter()
    for r in hit_all:
        for tag, pat in PATS.items():
            if re.search(pat, r['companyxx'], re.I):
                c[tag] += 1
    print('xxx:', dict(c.most_common()))


if __name__ == '__main__':
    main()
