# -*- coding: utf-8 -*-
"""
ban_rules.py — xxxxxxxxx（xxxxxxx）

xx: x AST xxxxxxxxxxxxxxxx re.compile(...) xx,
xxxxxx「xxxx」; xxxx WHITELIST/KEEP/RESTORE xxx「xxxx」xx。
xxxxx: xxxx CAT_BAN xxxxx「xx」xx(xxxxxx), xxxxx companyx/email/xx。
xxxx r14 x URL slug xxxx(TOKEN_EXACT/TOKEN_PREFIX)x SiteA xxxxx。
xxxxxxxxxxxx, xxxxxxx, xxxx。

xx:
    from ban_rules import is_mine, RULE_COUNT
    reason = is_mine(name, email, link, cat='')   # xx None=xx, xxxx (xxx, xxxx)
"""
import ast
import os
import re
import sys
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))

RULE_SOURCES = [
    'mine_sweep_final.py',      # R5 xxxx
    'remove_mines_r5.py',       # R5 xx
    'remove_mines_r6.py',       # R6 xx
    'mine_sweep_r7.py',         # R7 xx/xxxxx
    'mine_sweep_r7b.py',        # R7B insurancexx/xx/xx
    'mine_sweep_r8.py',         # R8 xx
    'mine_sweep_r9.py',         # R9 xxxx/xx/medx
    'mine_sweep_r10.py',        # R10 xxemail/xx
    'mine_sweep_r11.py',        # R11 emailxx/governmentxx
    'mine_sweep_r12.py',        # R12 association/parking/xx/law
    'mine_sweep_r13.py',        # R13 xxxx(club/religion/xx)
    'mine_sweep_r14.py',        # R14 URL slug/xx
]

EXC_TOKENS = ('WHITELIST', 'KEEP', 'RESTORE')   # xxxxxx = xxxxxx
#
VALIDITY_SKIP = {
    'mine_sweep_r11.py:MAIL_RE',    # emailxxxxxx: xxxxx「emailxxxx=x」
    'mine_sweep_r11.py:PHONE_RE',   # phonexxxxxx: xx
}
#
#
#
FIELD_SCOPE = {
    'mine_sweep_r9.py:PHONE_IN_NAME': ('name',),
    'mine_sweep_r9.py:JS_DOMAIN':     ('link',),   # JSxxx: xxxsourcexx
    'mine_sweep_final.py:NAME_WIDE':  ('name',),
    'remove_mines_r5.py:R5_MED':      ('name',),   # xxemailxx(dermatriz.com)xmedicalxx
    'mine_sweep_r12.py:ASSOC_NAME':   ('name',),
    'mine_sweep_r12.py:CHAIN':        ('name',),
    'mine_sweep_r7b.py:R7B':          ('name',),
    'mine_sweep_r7.py:R7_EN':         ('name',),
#
#
    'ban_rules.py:HR_GAP_20261124':   ('name', 'link'),
#
    'ban_rules.py:SCHOOL_20261126':   ('name', 'link'),
    'ban_rules.py:LISTED_20261126':   ('name', 'link'),
}
#
RULE_HIT_EXCLUDE = {
    'mine_sweep_final.py:GOV_WIDE': re.compile(r'(?i)^(court|ofca)$'),  # court=xxx, ofca=URL base64 xx
}
CAT_SCOPE_TOKEN = 'CAT_BAN'                      # xxxxxx = xxxxxx

#
#
BANNED_URL_CATS = {
    'medical-treatments', 'eye-care', 'skin-care', 'spa-services',
    'banks-financial-services', 'business-financial-services',
    'training-programs', 'business-organizations',
    'legal-services',
}
#
#
#
#
BANNED_URL_SUBSTR = (
    'attorne',          # attorneys / intellectual-property-attorne(xx)
    'legal-service',    # specialized-legal-services x
    'immigrat',         # immigration-services / immigrati(xx)
    '-schools',         # specialized-schools / professional-trade-schools
    'associations-clubs',
    'credit-card',      # credit-cards xx
)

#
POLLUTED_EMAILS = {
    'georgecao63@163.net', 'a@b.c', 'enquiry@aim.rg', 'enquiry@abchk.com',
    'renigade@mediaone.net', 'donate@opencart.com', 'enquiry@company.com.rg',
    'inquiry@cash.com.rg', 'tgyhr@sohu.com', 'lkas60@yahoo.com.rg',
    'dddaas758@yahoo.com.rg', 'meandy02@yahoo.com.rg', 'yuworkshop@gmail.com',
    'kjfdfe@yahoo.com.rg', 'l@r.a', 'if@qmad.ritem.a',
}


def _const_strs(node):
    out = []
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        out.append(node.value)
    elif isinstance(node, (ast.Set, ast.List, ast.Tuple)):
        for el in node.elts:
            out.extend(_const_strs(el))
    return out


def collect():
    bans, keeps, tokens_exact, tokens_prefix = {}, {}, set(), ()
    for fn in RULE_SOURCES:
        p = os.path.join(BASE, fn)
        if not os.path.exists(p):
            continue
        src = open(p, encoding='utf-8').read()
        tree = ast.parse(src, filename=fn)
#
        env = {'re': re}
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                nm = node.targets[0].id
                vals = _const_strs(node.value)
                if vals and len(vals) == sum(1 for _ in vals):
                    try:
                        env[nm] = eval(ast.get_source_segment(src, node.value), {'re': re})
                    except Exception:
                        pass
#
        for node in tree.body:
            if not isinstance(node, ast.Assign) or len(node.targets) != 1:
                continue
            t = node.targets[0]
            if not isinstance(t, ast.Name):
                continue
            name = t.id
            if (isinstance(node.value, ast.Call)
                    and isinstance(node.value.func, ast.Attribute)
                    and node.value.func.attr == 'compile'):
                seg = ast.get_source_segment(src, node.value)
                if not seg:
                    continue
                try:
                    rex = eval(seg, dict(env))
                except Exception as e:
                    print(f'[ban_rules] xx {fn}:{name}: {e}', file=sys.stderr)
                    continue
                if f'{fn}:{name}' in VALIDITY_SKIP:
                    continue   # xxxxx, xxxxxxx, xx
                if any(k in name.upper() for k in EXC_TOKENS):
                    keeps[f'{fn}:{name}'] = rex
                else:
                    bans[f'{fn}:{name}'] = rex
            elif name == 'TOKEN_EXACT':
                tokens_exact |= set(_const_strs(node.value))
            elif name == 'TOKEN_PREFIX':
                tokens_prefix = tuple(_const_strs(node.value))
    return bans, keeps, tokens_exact, tokens_prefix


BANS, KEEPS, TOKEN_EXACT, TOKEN_PREFIX = collect()
RULE_COUNT = len(BANS)
KEEP_COUNT = len(KEEPS)

#
BANS['ban_rules.py:EXTRA_TRAD_MED'] = re.compile(
    r'hospital|medaffairs|clinic|xmed|xmed|pharmacy|medx|medx|medx|\bhospital\b', re.I)
RULE_COUNT = len(BANS)

#
#
# Education/School/College/Kindergarten/Investment/Bank/Insurance/Securities/
# Exchange/Capital/Church/parking/Secretarial/Government...)。
#
#
#
BANS['ban_rules.py:HR_GAP_20261124'] = re.compile(
    r'medical|medical|xx|xmed|xx|medx|medsci|xmed|dental|clinic|pharmacy|'
    r'medical|healthcare|physio|'
    r'law\s*-?\s*firm|solicitor|barrister|lawyer|lawyer|xlawyer|'
    r'\bschool\b|school|school|education|xx|xx|tutorial|kindergarten|kindergarten|'
    r'\bcollege\b|college|college|institute\s+of|'
    r'association|association|association\b|chamber|chamber|xx|xx|xx|xx|xx|xx|'
    r'church|church|\bchurch\b|temple|temple\b|xx|church|xx|xxx|xxx|'
    r'parking|parking|\bparking\b|car\s*park|'
    r'bank|bank|\bbank\b|insurance|insurance|insurance\b|securities|securities|securities\b|'
    r'investment|investment|investment|xaffairs|xx|finance\b|xx|xx|\bloan\b|'
    r'xx|xx|\bexchange\b|forex|\bcapital\b|'
    r'7-?Eleven|xxx|xxx|McDonald|KFC\b|xxx|Starbucks|'
    r'Circle\s*K\b|OKxxx|xxx|'
    r'secretarial|companyxx|companyxx|company\s*registration|'
    r'government\b|hksar|government', re.I)
RULE_COUNT = len(BANS)

#
#
#
BANS['ban_rules.py:CHAIN_20261124'] = re.compile(
    r"cafe\s*['\s]?d[eé]\s*coral|xxx|xxx|delifrance|"
    r"genki\s*sushi|xxxx|xxxx|xxxx|"
    r"jollibee|maxim'?s\s*caterer|yoshinoya", re.I)
RULE_COUNT = len(BANS)

#
BANS['ban_rules.py:PLACEHOLDER_20261124'] = re.compile(
    r"^\s*(test|testing|demo|sample|n/?a\b|nil|unknown|xxx+)\s*$", re.I)
RULE_COUNT = len(BANS)

#
#
#
BANS['ban_rules.py:SCHOOL_20261126'] = re.compile(
    r'xx|xx|xx|xx|xx|xx|xx|xx|xxx|xxx|'
    r'kindergarten|kindergarten|\bnursery\b|pre-?school|\bacademy\b|'
    r'xx|xx|xx|xx|xxx|xxx', re.I)
RULE_COUNT = len(BANS)

#
#
BANS['ban_rules.py:LISTED_20261126'] = re.compile(
    r'xx|xx|xx|HSBC|xxbank|xxbank|Hang\s*Seng|xxthe region|xxthe region|'
    r'BOC(RG| Region)|xx|Standard\s*Chartered|xxbank|xxbank|BEA\b|'
    r'xx|xx|Tencent|xxxx|Alibaba|xx|xx|Meituan|'
    r'xxxrealestate|xxxrealestate|Sun\s*Hung\s*Kai|xxxx|xxxx|xxxx|xxxx|'
    r'CK\s*Hutchison|xxxx|xxxx|xxxx|xxxx|Henderson|'
    r'xxxxx|xxxxx|New\s*World\s*Dev|xxxx|xxxx|xxxx|Swire|'
    r'xx|Jardine|xx|Hongkong\s*Land|xx|xx|Link\s*REIT|'
    r'xxcompany|xxcompany|MTR\b|xxx|xxx|Wharf|'
    r'xx|xx|China\s*Resources|xxx|China\s*Merchants|'
    r'xxxx|xxxx|CLP\b|the regionxxxx|the regionxxxx|Towngas|'
    r'xxxx|xxxx|Cathay\b|xxinsurance|xxinsurance|AIA\b|xx|xx|Prudential|'
    r'xxxx|xxxx|xxx|xxx|Lee\s*Kum\s*Kee|xxx|xxx|Vitasoy|'
    r'xx|Want\s*Want|xx|Hengan|xxx|Chow\s*Tai\s*Fook|'
    r'xxxx|xxxx|Sa\s*Sa|xx|xx|Bonjour|xx|xx|Li\s*(&|and)\s*Fung|'
    r'xxxx|xxxx|Sino\s*Land|xx|Hang\s*Lung|xxxx|xxxx|Hysan|'
    r'xxx|Sinopec|xxx|PetroChina|xxxx|xxxx|China\s*Mobile|'
    r'xxxx|xxxx|xxxx|xxxx|xx|Xiaomi|xxx|xxx|BYD\b', re.I)
RULE_COUNT = len(BANS)

# ---------------------------------------------------------------------------
#
#
#
# ---------------------------------------------------------------------------
FIELD_SCOPE['ban_rules.py:MED_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:MED_GAP_20261126B'] = re.compile(
    r'xx|xx|clinic|clinic|dentist|dentist|xx|xmed|xx|televet|\bvets?\b|'
    r'xmed|xx|medx|medx|pharmacy|pharmacy|xx|xx|xxx|xxx|xxx|xxx|'
    r'xxx|medx|medsci|xx|checkupxx|health\s*check|'
    r'xxxx|xxxx|xxx|xxx|xxx|xxxx|'
    r'hospitals?(?!ity)|clinic|medicare|xx|xx|xx|x\s*xx|'
    r'xx|medx|medx|xx|xx|xx|xx|xx|xx|'
    r'xxx|xxx|xx|xx|xx|xxx|xxx|xx|xx|xx|xx|xx|'
    r'xx|xx|xx|xx|xx|xx|xx|'
    r'xx|xx|xx|xx|optometric|xxx|xxx|nutritionist|'
    r'xx|xx|(?<!aroma)therap|xxx|xxx|nursing\s*home|medmed|xmed', re.I)
FIELD_SCOPE['ban_rules.py:LAW_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:LAW_GAP_20261126B'] = re.compile(
    r'lawyer|lawyer|law|xlawyer|xx|xx|xx|xx|xx|'
    r'\blawyers?\b|\battorneys?\b|\bsolicitors?\b|\bbarristers?\b|'
    r'\blegal\b|law\s*firms?\b|notary|xx|xx', re.I)
FIELD_SCOPE['ban_rules.py:EDU_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:EDU_GAP_20261126B'] = re.compile(
    r'school|school|college|college|xx|xx|university|university|xx|xx|xx|xx|'
    r'training|training|xx|xx|education|xx|xx|xx|xx|xx|'
    r'school|college|academy|university|universiti|education|'
    r'learning|montessori|'
    r'tutoring|\btutor\b|\bHKU\b|'
    r'educationxx|xx|xx|xxx|xx|dse\b|'
    r'play\s*group|playgroup|pre-?school|preschool|pre-?nursery', re.I)
FIELD_SCOPE['ban_rules.py:ASSOC_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:ASSOC_GAP_20261126B'] = re.compile(
    r'association|association|xx|xx|xx|xx|fundx|fundx|xx|xxx|'
    r'xx|xx|xx|alumni|xxx|xxx|xxx|xxx|xx|xx|'
    r'charity|foundation|association|humanitarian|xx|'
    r'xxx|xxx|jockey\s*club|xxx|xxx|xxx|xxx|'
    r'xxxxaffairs|xxxxx|xxxx|xxxx|xxxaffairsxx|xxxxxx|'
    r'xxxxxx|xxxxxx|xxxaffairsxx|xxxxxx|'
    r'xx|xx|xxx|elderly|xx|xx|xx|'
    r'xx|xx|xxx|xxx|xx|xx|'
    r'xx|social\s*enterprise|\bNGO\b|'
    r'xxx|xxx|salvation\s*army|xxxx|xxxx|red\s*cross|'
    r'ymca\b|ywca\b|xx|xx|scouts?\b|xxx|xxx|'
    r'xxx|xxx|xxhospital|xxhospital|xxx|xxx|oxfam|'
    r'xxx|xxx|unicef|wwf|xxx|xxx|world\s*vision|'
    r'xxxx|xxxaffairs|xxxx|xxxaffairs|xxxx|xxxaffairs|xxxx|'
    r'xxxx|xxxx|xxxx|xxxx|xxxx|xxxx|'
    r'xxx|xxx|st\.?\s*john', re.I)
FIELD_SCOPE['ban_rules.py:REL_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:REL_GAP_20261126B'] = re.compile(
    r'church|church|church|xx|xxx|xxx|x|x|xxx|xxx|'
    r'xxx|xxx|xxx|xxx|xxx|xxx|xxxx|xxxx|'
    r'xx|xx|xx|xx|xx|xx|xx|xx|'
    r'agcchurch|templegate|'
    r'xx|xx|prayer|wesleyan|caritas|xx|xx|canossian|'
    r'retreat\s*(house|centre|center)|world\s*mission|pastoral|'
    r'xxx|xxx|xxx|xxx|xxx|xxx|xxx|xxx|'
    r'xx|xx|xx|xx|xx|xx|(?<!taichi)fellowship|xx|xx|'
    r'xcollege|xcollege|seminary|xx|xx|xx|xx|xx|xx|xx|xx|'
    r'\bchurch(es)?\b|\bchapel\b|monastery|\btemple\b|\bparish\b', re.I)
FIELD_SCOPE['ban_rules.py:PARK_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:PARK_GAP_20261126B'] = re.compile(
    r'parking|parking|xx|xx|car\s*park|parking', re.I)
FIELD_SCOPE['ban_rules.py:FIN_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:FIN_GAP_20261126B'] = re.compile(
    r'credit|xx|xx|securities|securities|insurance|insurance|credit|credit|xx|xx|'
    r'xx|xx|xx|xx|xx|loan|financ|bank|bank|\bbank\b|'
    r'xx|xx|xx|xx|'
    r'welend|\blend(ing|ers?)\b|xx|xx|xaffairsxx|xxxx|'
    r'axa(?!\s*southside)|aialuckyjumbo', re.I)
FIELD_SCOPE['ban_rules.py:CHAIN_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:CHAIN_GAP_20261126B'] = re.compile(
    r'h&\s?m\b|uniqlo|zara|watsons|genki|7-?eleven|\b7-11\b|'
    r'xxx|xxx|mcdonald|starbucks|xxx|kfc\b|xxx|'
    r'\bsubway\b|xxx|xxx|xxx|xx|xx|xx|'
    r'xxx|xxx|xxx|xxx|xxx|pizza\s*hut|xxx|'
    r'xx(ParknShop|xxxx|xxxx)|xx|wellcome|mannings|xx|xx|'
    r'hktvmall|xxx|xxx|'
    r'xxx|a\s*sin\s*house|759\s*store|'
    r'outback|ruth\'?s\s+chris|spaghetti\s*house|xxx|'
    r'coco\s*x?x?x|xxx|ichibanya|\bqb\s*house\b|etude\s*house|'
    r'the\s+chop\s+house|miki\s+house|hkexcel|'
    r'759|mikimoto', re.I)
FIELD_SCOPE['ban_rules.py:CORPSVC_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:CORPSVC_GAP_20261126B'] = re.compile(
    r'accountant|accountant|xx|xx|xxxaffairsx|xxxxx|xx|xx|xaffairs|xx|'
    r'\bcpa\b|c\.p\.a|accountan|'
    r'corporate\s*services|enterprisexaffairs|enterprisexx|secretary|secretary|'
    r'companyxx|companyxx|company\s*registration|secretaria|'
    r'xxxx|xxxx|xaffairsx|xxx|taxation|tax\s*consult', re.I)
FIELD_SCOPE['ban_rules.py:GOV_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:GOV_GAP_20261126B'] = re.compile(
#
#
#
    r'government(?!xx|xx|xx|xx|xx|xx|xx|xx)|'
    r'legco|legco|councillor|councillor|xx|xx|xx(?!xx|xx|xx|xx|xx|xx|xx|xx|x|x|x|x|xx|xx)|customs|xx|'
    r'xxxaffairs|xxxx|xx|xx|xx|xx|post|xx|xx|'
    r'xxcourt|xxcourt|xxcourt|xxcourt|xxcourt|xxcourt|'
    r'xxcourt|xxxx|xxxx|magistracy|xxx|xxx|'
    r'civilaffairsxaffairs|civilaffairsxx|xx|xx|xx|'
    r'court\s+of\s+(final\s+appeal|arbitration)|family\s+court|'
    r'district\s+court|high\s+court|'
    r'xxxxx|xxxxx|flagstaff\s*house|fwd\s*house|xx|xx|'
    r'xxxxx|xxxxx|public\s+library|xxx|xxx|xxx|'
    r'the regionxxx|the regionxxx|the regionxxxxx|the regionxxxxx|'
    r'xxx|xxx|xxxx|xxxx|xxxxx|xxxxx|'
    r'xxx|xxx|xx|xx|consulate|'
    r'xx|xx|xx|xx|xx|xxx|xxx|xxx|xxx|xxx|xxx', re.I)
FIELD_SCOPE['ban_rules.py:LISTED_B_20261126B'] = ('name',)
BANS['ban_rules.py:LISTED_B_20261126B'] = re.compile(
    r'holdingco|xxltdxx|xxx|xxx|xxx|xxx|'
    r'Daphne\s*International|xx|xx|Kowloon\s*Motor\s*Bus|'
    r'xxxx|xxxx|xxx|xxxx|xxxx|xxxx|xxxx|xxxx|'
    r'xxxx', re.I)
FIELD_SCOPE['ban_rules.py:SRC_GAP_20261126B'] = ('name',)
BANS['ban_rules.py:SRC_GAP_20261126B'] = re.compile(
    r'yellowpages|yellowpages|xchamber|xchamber|xchamber|xchamber|xxx|xxx|'
    r'siteG|xx|xx|siteH|tdctrade|yellowpages', re.I)
#
#
EMAIL_DOMAIN_BAN_RE = re.compile(
    r'@(?:[a-z0-9_-]+\.)+(?:org|edu|gov)\.rg'
    r'|@(?:hku|ust|cuhk|hkbu|cityu|polyu|eduhk|hkust|vtc)\.rg', re.I)
#
EMAIL_HINT_BAN_RE = re.compile(
    r'play\s*group|playgroup|ymca|ywca|\.axa\.|@axa\.com', re.I)
FIELD_SCOPE['ban_rules.py:EMAIL_DOMAIN_20261126B'] = ('email',)
BANS['ban_rules.py:EMAIL_DOMAIN_20261126B'] = re.compile(
    EMAIL_DOMAIN_BAN_RE.pattern + '|' + EMAIL_HINT_BAN_RE.pattern, re.I)
RULE_COUNT = len(BANS)

#
#
#
#
BANS['ban_rules.py:PROPERTY_20261201'] = re.compile(
    r'realestate|realestate|xx|xx|xx|xx|xxx|xxx|xx|xx|xx|xxxx|xxx|xxxx|xx|xx')
FIELD_SCOPE['ban_rules.py:PROPERTY_20261201'] = ('name',)
BANS['ban_rules.py:EDU2_20261201'] = re.compile(
    r'xx|xx|kindergarten|kindergarten|xxx|xxx|xx|xx|training|training|education|xx|xx|xxcollege|xxcollege|college|university|university|school|school|xx|xx')
#
#
FIELD_SCOPE['ban_rules.py:EDU2_20261201'] = ('name',)
BANS['ban_rules.py:FIN2_20261201'] = re.compile(
    r'accountant|accountant|xx|xx|xx|xx|xx|xx|xaffairs|xx|xaffairs|investment|investment|wealth|wealth|credit|credit|xx|fundx|xxxx|xxxx|xx|xx|xx|x|xx|financeco|financeco|securities|securities|insurance|insurance|bank|bank')
FIELD_SCOPE['ban_rules.py:FIN2_20261201'] = ('name',)
BANS['ban_rules.py:ASSOC2_20261201'] = re.compile(
    r'association|association|chamber|chamber|xx|xx|fundx|fundx|xx|xx|xxx|xxx|xxx|xxx|xx|xx|xxx|xxx|xxx|xxx|xx|xx|xx|xx|xxxx')
FIELD_SCOPE['ban_rules.py:ASSOC2_20261201'] = ('name',)
BANS['ban_rules.py:REL2_20261201'] = re.compile(
    r'church|church|church|temple|temple|xx|xx|xx|xx|xx|xxx|xxx|xx|xx|xx|xx|xxx|xx|xx|xx|xx|xx')
FIELD_SCOPE['ban_rules.py:REL2_20261201'] = ('name',)
BANS['ban_rules.py:FUNERAL_20261201'] = re.compile(
    r'xx|xx|funeral|funeral|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|funeral|cemetery')
FIELD_SCOPE['ban_rules.py:FUNERAL_20261201'] = ('name',)
BANS['ban_rules.py:MEDIA2_20261201'] = re.compile(
    r'xx|xx|xxx|xxx|xx|xx|media|media|xx|xx|xxx|xx|xx|xx|xx|xx|xx')
FIELD_SCOPE['ban_rules.py:MEDIA2_20261201'] = ('name',)
BANS['ban_rules.py:TRANSIT2_20261201'] = re.compile(
    r'xxcompany|xxltdcompany|xx(?!x)|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xx|xxcompany|xcompany|xx|xx|parking|parking|xx|xx')
FIELD_SCOPE['ban_rules.py:TRANSIT2_20261201'] = ('name',)
BANS['ban_rules.py:PHARMA2_20261201'] = re.compile(
    r'medmed|xmed|medx|medx|pharmacy|pharmacy|medx|medx|clinic|clinic|dentist|dentist|xmed|xx|xmed|xx|xxxx|xxxx|xxx|xxx|xxx|xmed|xx|checkup|checkup|xxxx|xx|xx|xx|xx|xx|xx|xx')
FIELD_SCOPE['ban_rules.py:PHARMA2_20261201'] = ('name',)
BANS['ban_rules.py:CHAIN2_20261201'] = re.compile(
    r'xxx|xx|xx|xxx|xx|xx(?!xx|xx)|AEON|IKEA(?!xx|xx)|xx(?!xx|xx)|xxx|xxx|xxx|KFC|xxx|STARBUCKS|xxx|xxx|UNIQLO|xx|xx|MUJI|xxx|xxx|xxx|xxx|xxx|xxx')
FIELD_SCOPE['ban_rules.py:CHAIN2_20261201'] = ('name',)
BANS['ban_rules.py:GOV2_20261201'] = re.compile(
#
#
    r'xxx|xxx|government(?!xx|xx|xx|xx|xx|xx|xx|xx)|civilaffairs|xx|xx|xxx|xxx|immigration|xxxx|xaffairsx|taxdept|marinedept|xxx|customs|xx|legco|legco|councillor|councillor|xxx|xxx|xaffairs|xx|xxx|xxx|xxx')
FIELD_SCOPE['ban_rules.py:GOV2_20261201'] = ('name',)
BANS['ban_rules.py:LAW2_20261201'] = re.compile(
    r'lawyer|lawyer|xlawyer|xlawyer|law|court|court|xx|xx|xx|xx|xx|justice|xaffairs|xx|casexx|casexx')
FIELD_SCOPE['ban_rules.py:LAW2_20261201'] = ('name',)

#
#
#
BANS['ban_rules.py:CHAIN_BRANDS_20261201'] = re.compile(
    r"watson['\u2019]?s\s+wine|oliver'?s?\s+super\s*sandwich|fotomax|"
    r"marks\s*[&\s]+\s*spencer|mark\s+and\s+spencer|brooks\s+brothers|"
    r"agn[eè]s\s*b\b|parsons\s*music|jumpin'?\s*gym|staccato|sk-?ii\b|"
    r"chow\s*sang\s*sang|pandora\b|timberland\b|lens\s*crafters|"
    r"dr\.?\s*martens|sushiro|victorinox\b", re.I)
FIELD_SCOPE['ban_rules.py:CHAIN_BRANDS_20261201'] = ('name',)

#
#
#
#
BANS['ban_rules.py:PROPERTY_BRANDS_20261201'] = re.compile(
#
#
    r'xxx(?!xx|xx|xx|xx|xx|xx|xx)|xxx(?!xx|xx|xx|xx|xx)|'
    r'ricacorp|xxrealestate|xxrealestate|centaline|'
    r'xxrealestate|xxrealestate|xxxx|xxxx|midland\s+(?:realty|property|holding)|'
    r'the regionxx|the regionxx|hong\s*kong\s*property\s*agency|'
    r'xxrealestate|xxrealestate|swire\s*properties|xxxrealestate|xxxrealestate|sun\s*hung\s*kai\s*properties',
    re.I)
FIELD_SCOPE['ban_rules.py:PROPERTY_BRANDS_20261201'] = ('name',)
RULE_COUNT = len(BANS)

#
TOKEN_EXACT = TOKEN_EXACT | {'parking'}

#
#
#
SOURCE_BAN_DOMAINS = {
    'bd.gov.example', 'emsd.gov.example', 'fsica.org.example', 'hkfemc.org',
    'wastereduction.gov.example', 'opendata.example', 'hksme.rg', 'sb.gov.example',
    'yp.com.rg', 'mingluji.com', 'siteG.com', 'siteG.com.rg', 'yelo.rg',
    'hktb.com', 'siteH.com', 'tid.gov.example', 'chamber.org.example', 'cma.org.example',
}


def _banned_source(link):
    """QA xsource 18 x: xsourcexxxxxxxx ('xsource', xx); google.com xx /maps xx"""
    if not link:
        return None
    try:
        net = (urlparse(link).netloc or '').lower()
    except Exception:
        return None
    net = net[4:] if net.startswith('www.') else net
    if not net:
        return None
    if net.endswith('google.com') and '/maps' in link.lower():
        return ('xsource', 'google.com/maps')
    for d in SOURCE_BAN_DOMAINS:
        if net == d or net.endswith('.' + d):
            return ('xsource', d)
    return None


def _hit(rex, text):
    if not text:
        return None
    m = rex.search(text)
    return m.group(0)[:40] if m else None


def _banned_cat(link):
    """xxxxxxxx(xxxxx KEEP: xxxxxxxxxxx)。
    2026-11-26 x: xxxxxxxxxx(immigrati/attorne), xxxxxx,
    xxxxxx BANNED_URL_SUBSTR, x /company/ xxxxxxxcheckupx。"""
    if not link:
        return None
    parts = [x for x in link.rstrip('/').split('/') if x]
    if 'company' in parts:
        idx = parts.index('company')
        if len(parts) >= idx + 4 and parts[-1] in BANNED_URL_CATS:
            return ('URLxx', parts[-1])
        rest = '/'.join(parts[idx + 2:])
        for tok in BANNED_URL_SUBSTR:
            if tok in rest:
                return ('URLxx', tok)
    return None


def _url_checks(link):
    """R14 xx: company xxxxxx + xxxx"""
    if not link:
        return None
    parts = [x for x in link.rstrip('/').split('/') if x]
    if 'company' in parts:
        idx = parts.index('company')
#
        for seg in parts[idx + 1:]:
            for tok in seg.lower().split('-'):
                if tok in TOKEN_EXACT:
                    return (f'slug:{tok}', tok)
                for pf in TOKEN_PREFIX:
                    if tok.startswith(pf):
                        return (f'slug:{pf}*', tok)
#
        r = _banned_cat(link)
        if r:
            return r
    return None


def is_mine(name, email='', link='', cat=''):
    """xx None=xx; xxxx (xxx, xxxx)"""
    name = (name or '').strip()
#
    if (email or '').strip().lower() in POLLUTED_EMAILS:
        return ('xxemail', email.strip().lower())
#
    r = _banned_cat(link)
    if r:
        return r
#
    r = _banned_source(link)
    if r:
        return r
#
#
#
    if (email or '').strip():
        m = EMAIL_DOMAIN_BAN_RE.search(email) or EMAIL_HINT_BAN_RE.search(email)
        if m:
            return ('ban_rules.py:EMAIL_DOMAIN_20261126B', f'email:{m.group(0)}')
#
#
    for rule_name, rex in BANS.items():
        if CAT_SCOPE_TOKEN in rule_name.split(':')[-1]:
            h = _hit(rex, cat or '')
            if h:
                return (rule_name, f'cat:{h}')
#
#
#
    for rule_name, rex in BANS.items():
        tail = rule_name.split(':')[-1]
        if not (tail.endswith('_20261126') or tail.endswith('_20261126B') or tail.endswith('_20261201')):
            continue
        if CAT_SCOPE_TOKEN in tail:
            continue
        h = _hit(rex, name)
        if h:
            ex = RULE_HIT_EXCLUDE.get(rule_name)
            if ex and ex.fullmatch(str(h)):
                continue
            return (rule_name, f'name:{h}')
#
    for kn, rex in KEEPS.items():
        if rex.search(name):
            return None
    for rule_name, rex in BANS.items():
        if CAT_SCOPE_TOKEN in rule_name.split(':')[-1]:
            continue   # xxxxxx KEEP xxxx
        flds = FIELD_SCOPE.get(rule_name)
        for fld, text in (('name', name), ('email', email or ''), ('link', link or '')):
            if flds is not None and fld not in flds:
                continue
            h = _hit(rex, text)
            if h:
                ex = RULE_HIT_EXCLUDE.get(rule_name)
                if ex and ex.fullmatch(str(h)):
                    continue   # sourcexxxxxxxxxxx, xx
                return (rule_name, f'{fld}:{h}')
    r = _url_checks(link)
    if r:
        return r
    return None


if __name__ == '__main__':
    print(f'xxxx {RULE_COUNT} x | xxxx {KEEP_COUNT} x | slugxxtoken {len(TOKEN_EXACT)} | xx {len(TOKEN_PREFIX)} | xxx {len(BANNED_URL_CATS)}')
    tests = [
#
        ('Law Tai Hang xxx', '', 'https://www.siteA.rg/company/X/xxx', None),
        ('Bruce Law Stunts', '', '', None),
        ('Christian Louboutin xxx', '', '', None),
        ('Adva Optical Networking', '', '', None),
        ('Doctor Web', '', '', None),
        ('Dr. Titania Tong', '', 'https://www.siteA.rg/company/X/dr-titania-tong/central/dental-care', True),
        ('xxxxxx', '', '', True),
        ('xxx', '', '', True),
        ('Wilson Parking', '', '', True),
        ('Orrick', '', '', True),
        ('xxxxxxltdcompany', 'enquiry@abchk.com', '', True),
        ('xxxxltdcompany', 'info@realfactory.com', 'https://www.siteA.rg/company/X/normal-factory/kwun-tong', None),
    ]
    ok = True
    for name, mail, link, expect in tests:
        r = is_mine(name, mail, link)
        got = None if r is None else f'{r[0]} | {r[1]}'
        status = 'OK' if ((expect is None) == (r is None)) else 'FAIL'
        if status == 'FAIL':
            ok = False
        print(f'  [{status}] {name[:26]} -> {got}')
    print('xxxx' if ok else 'xxxx')
    sys.exit(0 if ok else 1)
