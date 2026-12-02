# -*- coding: utf-8 -*-
"""xxxxxxx(xx 2026-12-02 xx: xxxxxxxxxxxx).

xx: xxxxxxxxxx + xxxxxxxxxxxxx.
xxx: xxxx / xxxx / xx —— xx import xxx, xxxxx.

xx:
    from sensitive_filter import sensitive_hit
    why = sensitive_hit(name, cat)   # None=xxxxxxx / xx=xxxxx
"""
import re

#
SAFE_CAT = {'xxxx','xxxx','xx','mfg','xxxx','xxxx',
            'xxxx','mfgxx','xxxx','xxxx','xxxx',
            'xxxx','xxxx','xxxx'}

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
            r'immigration|government|(?<!food\s)(?<!food)court\b|law\s*court|legislative|'
            r'attorney|solicitor|barrister|law\s*firm|\blegal\b',
 'medicalxx': r'hospital|hospital|clinic|clinic|medical|medical|xmed|xx|xmed|xx|dentist|dentist|'
            r'pharmacy|pharmacy|medx|medx|hospital|clinic|medical|physician|dentist|'
            r'traditional\s+chinese\s+medicine|xx|xx|xx|xx|'
            r'xxxx|xxxx|health\s*centre|medical\s*centre|medi\s*centre',
 'financesecurities': r'bank|bank|insurance|insurance|securities|securities|investment|investment|wealth|wealth|xxxx|xxxx|'
            r'\bbank\b|\binsurance\b|\bsecurities\b|asset\s*management|'
            r'wealth\s*management|financial\s*services|_stock\s*broking',
 'educationschool': r'school|school|college|university|university|education|training|training|xx|xx|kindergarten|xxx|'
            r'\bschool\b|\bcollege\b|\bacademy\b|\buniversity\b|institute\s*of|'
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
RETAIL_SAFE = re.compile(
    r'beauty|salon|spa|cosmetic|skincare|xx|xx|xx|xx|'
    r'bakery|cake|bread|dessert|restaurant|cafe|coffee|kitchen|dining|food\s*court|foodcourt|food|'
    r'xx|xx|xx|xx|xx|xx|xx|xx|xx|xxx|xxx|'
    r'\bholdings?\b|\bgroup\b|centre|center|'
    r'xx|xx|xx|xx|xx|xx|x|x|x|x', re.I)

#
#
KNOWN_BAD_NAMES = {
    'xxxxxxx','xxxxx','society for the prevention of cruelty to animals (hong kong) trustees incorporated',
    'ccb premier banking center','grace yu （yu hsin tzu xxx） - traditional chinese medicine in hong kong - women\'s health',
    'the legislative council complex','y.e.s. training institute',
    'shiny eyesxxx－xx xx xx xxx xxxx xxxxxx xxx xxx xxx xxxxx xxxx xx',
    'west kowloon law courts building','xxxxxxxx','xxxxxxxx',
    'hung fook tong holdings ltd','texwinca holdings','gea institute singapore - overseas research campus hong kong',
    'hong kong sex culture society limited','st. stephen\'s society','xxxxxaffairsfund',
    'satmed health','xxx - xxxx，xxxxxx','xxxxxx xxxxxxx',
    'highway holdings limited',
}
_KNOWN_LOW = {n.strip().lower() for n in KNOWN_BAD_NAMES}


#
NO_EXEMPT = re.compile(
    r'xx|xx|xx|xx|traditional\s+chinese\s+medicine|xmed|xx|'
    r'xxxx|xxxx|medical\s+centre|medi\s*centre|'
    r'xx|court|court|government|immigration|government|legislative|court\b|'
    r'church|church|church|temple|temple|xx|xx|xx|xx', re.I)


def sensitive_hit(name, cat):
    """xx None=xxxxxxx; xxxxxxxxxxxx."""
    name = (name or '').strip()
    cat = (cat or '').strip()
    low = name.lower()
#
    if low in _KNOWN_LOW or any(low.startswith(k[:30]) for k in _KNOWN_LOW if len(k) >= 30):
        return 'xxxxx'
    hits = [k for k, rex in SENS_RE.items() if rex.search(name)]
    if hits:
#
#
        if cat in SAFE_CAT and RETAIL_SAFE.search(name) and not NO_EXEMPT.search(name):
            return None
        return '+'.join(hits)
    if cat not in SAFE_CAT:
        return f'xxxxx[{cat}]'
    return None
