# -*- coding: utf-8 -*-
"""xxxx v2: xxxxxx + xxxxxxxx.
xxxx(xxxxx 'xxxxxxxxx, xxxxxx'):
  A xxx/xxxxx            -> xxx(xx)
  B xxxxx 21 x             -> xxx(xx)
  C xxxxx·xxxxxx       -> xxx(xx: xxxxxx)
  D xxxxxxx/xxxxxxx  -> xxx(xxx)
  E xxxxxx                 -> xxxxxxx(x)
"""
import sys, re, csv, os
from collections import Counter
sys.path.insert(0, '.')
import ban_rules
from rescreen_delivery_20261202 import read_xlsx
from suppression_filter import build_suppression, phone8, HISTORY

rows = read_xlsx('../20261202_10000.xlsx')[1]
#
#
#
KNOWN = set()  # xxxxxxxx，xxxxxx；xxxx final_clear xx

#
SAFE_CAT = {'xxxx','xxxx','xx','mfg','xxxx','xxxx',
            'xxxx','mfgxx','xxxx','xxxx','xxxx',
            'xxxx','xxxx','xxxx'}

#
#
#
SENS = {
 'religionxx': r'church|church|church|temple|temple|xx|xx|xx|xx|xxx|xxx|xx|xx|xxx|'
            r'\bchurch\b|\btemple\b|\bchapel\b|\bgospel\b|\bministry\b|\bparish\b|'
            r'xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xcollege|xcollege|'
            r'xx|xxx|xxx|xxx|xxx|xxx|xxx|xxx|'
            r'x|x(?!.*(x|x|x|x))',
 'xxxx': r'association|association|chamber|chamber|xx|xx|xx|xx|xx|xx|fundx|fundx|'
            r'xx|charity|foundation|association|\bngo\b|xx|xx|xxx|xxx|'
            r'xxx|xxx|xxx|xxx|xxx|xxx|'
            r'\bsociety\b(?!.*(beauty|food|trading|ltd|motor|garage))',
 'governmentlaw': r'government|legco|legco|councillor|councillor|court|court|lawyer|lawyer|xlawyer|xlawyer|'
            r'immigration|xxxx|xx|xx|xxx|xxx|xxx|xxx|xxx|'
            r'immigration|government|court\b|law\s*court|legislative|'
            r'attorney|solicitor|barrister|law\s*firm|\blegal\b',
 'medicalxx': r'hospital|hospital|clinic|clinic|medical|medical|xmed|xx|xmed|xx|dentist|dentist|'
            r'pharmacy|pharmacy|medx|medx|hospital|clinic|medical|physician|dentist|'
            r'traditional\s+chinese\s+medicine|xx|xx|xx|xx|'
            r'xxxx|xxxx|health\s*centre|medical\s*centre|medi\s*centre',
 'financesecurities': r'bank|bank|insurance|insurance|securities|securities|investment|investment|wealth|wealth|xxxx|xxxx|'
            r'\bbank\b|\binsurance\b|\bsecurities\b|asset\s*management|'
            r'wealth\s*management|financial\s*services|_stock\s*broking',
 'educationschool': r'school|school|college|university|university|education|training|training|xx|xx|kindergarten|xxx|'
            r'\bschool\b|\bcollege\b|\bacademy\b|\buniversity\b|institute\s+of|'
            r'\btutor\b|tutorial|training\s+institute|reading\s+centre|xxxx|xxxx',
 'publiccoxx': r'\bholdings?\s+(?:limited|ltd|co)\b.*\b(?:group|international)\b|'
            r'hung\s+fook\s+tong|texwinca|highway\s+holdings|'
            r'holdingco|\blisted\s+company\b',
 'realestatexx': r'realestate|realestate|xx|xx|xx|xx|real\s*estate|property\s+agency|xxxx',
 'funeral': r'x|x|xx|xx|funeral|cemetery|crematorium',
 'media': r'xx|xx|xxx|xxx|xxx|media|media|news\s*agency|newspaper|'
         r'\bmedia\b(?!\s*(tech|solutions|creative))',
 'xxxx': r'xxcompany|xxltd|\bferry\b|xx|xx|xxcompany|xx|xx|xx|xx|'
            r'parking|parking|parking\s*(lot|garage)|\btransit\s*(authority|system)',
 'xxxxxx': r'sex\s*culture|xxx|xxxx|x|x\s*x|casino',
}
SENS_RE = {k: re.compile(v, re.I) for k, v in SENS.items()}

#
#
RETAIL_SAFE = re.compile(
    r'beauty|salon|spa|cosmetic|skincare|xx|xx|xx|xx|'
    r'bakery|cake|bread|dessert|restaurant|cafe|coffee|kitchen|dining|food|'
    r'xx|xx|xx|xx|xx|xx|xx|xx|xx|xxx|xxx|'
    r'\bholdings?\b|\bgroup\b|centre|center|'
    r'xx|xx|xx|xx|xx|xx|x|x|x|x', re.I)

sup = build_suppression(HISTORY)
hard, sens_hit, catsafe, clean = [], [], [], []
for i, r in enumerate(rows, 1):
    name = r.get('companyxx', '')
    cat = r.get('xx', '').strip()
    phone = r.get('phone', '')
    mail = r.get('email', '')
    link = r.get('xsourcexx', '')
    res = ban_rules.is_mine(name, mail, link, cat)
    if res:
        hard.append((i, name, f'xxx:{res[0]}|{res[1]}'))
        continue
    if phone8(phone) in sup.phones:
        hard.append((i, name, 'xxxxxxx'))
        continue
    if i in KNOWN:
        sens_hit.append((i, name, 'xxxxx'))
        continue
    hits = [k for k, rex in SENS_RE.items() if rex.search(name)]
    if hits:
#
        if cat in SAFE_CAT and RETAIL_SAFE.search(name):
            clean.append((i, name))
            continue
        sens_hit.append((i, name, '+'.join(hits)))
        continue
    if cat not in SAFE_CAT:
        sens_hit.append((i, name, f'xxxxx[{cat}]'))
        continue
    clean.append((i, name))

problems = hard + sens_hit
print(f'x {len(rows)} | xxx {len(problems)} (xxx{len(hard)}+xx{len(sens_hit)}) | xxxxxxx {len(clean)}')
print('\n===== xx/x xxxx =====')
c = Counter()
for _, _, h in problems:
    for k in h.split('+'):
        c[k.split('[')[0].replace('xxx:', '')] += 1
for k, n in c.most_common():
    print(f'  {n:5} {k}')
inlist = {i for i, _, _ in problems}
miss = sorted(KNOWN - inlist)
print('\nxx21x:', 'xxxx' if not miss else f'x {miss}')

out = '../sensitive_audit_v2_20261202.csv'
with open(out, 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['xx','companyxx','xxxx'])
    for i, n, h in sorted(problems):
        w.writerow([i, n, h])
print('xx:', os.path.abspath(out))

print('\n===== xxxxxx =====')
for i, n, h in sorted(problems):
    print(f'{i:6} [{h[:30]}] {n[:64]}')
