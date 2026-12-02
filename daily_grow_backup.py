# -*- coding: utf-8 -*-
"""
daily_grow_backup.py — xxxxxxxxxxx（xxxxx, xxxxx）

xxxx(QA xx: xxxx, xxxxxxxx):
  xxx: QA xfilterxxxxxx(xxxxxx)
  xxxxx:
    1. xfilterxx: xxxxxxxxxx(xxxx/xx, xxxxxxxxfilter)
    2. xxxx → xxxxx: SiteA ≤--batch-urls xxx URL(ALTCHA xxxx+TLS xx)
                 → SiteA xxxx OpenStreetMap ≤--osm-cells-round x(xxxxx)
    3. filterxxclean: xxxxx → xxxx(phone+xxx) → xxxx(ban_rules)
    4. xxxxxxx CSV(xxxx, xxx state)
    5. xxxxxx → xx 1 xxx(xxx, xxxxxx)
  xx(xxxx, xxxx):
    R1 xxxfilter / R2 xxxx(xxxx+xxxxxx) / R3 dataxx
    xxxxxxxxxxxxx「xsourcexx」x REJECT(xxxx)
    xxxxxxxxx → xxxxxxxxx, xxxxxxx
  xxxxxxx → xxx D x SQLite datax(db_sync.py --prune, xx)
  xsourcexx: xx --dry-wait xxx(xx sitemap xxxdata), xx
  --dry-giveup xxxxxxxxxx(xxxxdata, xxx rc=2)

xxxxx(state_ingest.json):
  HF/OSM/EP   = xxxxxsourcex key(xxxx x xxxxxxxphonex)
  REJECT      = xxxxx「xsourcexx」(filterxxxxxxxx, xsourcexxxx)
  x/xxxxxx seen: xxxxxxxxxxfilter

xx:
  python daily_grow_backup.py                     # xxxx(xx 1 xx/x)
  python daily_grow_backup.py --max-add 0         # xxx, xxxxsource
  python daily_grow_backup.py --max-add 100 --batch-urls 30 --osm-cells-round 1   # xxxx
  python daily_grow_backup.py --no-download       # xx sitemap xx
  python daily_grow_backup.py --proxy             # xxxxx mihomo xx(7890)
  python daily_grow_backup.py --dry-run           # xx: xxxxxx
  python daily_grow_backup.py --no-osm            # xx OSM source
  python daily_grow_backup.py --with-ep           # xx Europages xx(xxx)

xxx: 0=xxxx(xxxxxxxxx) | 2=xxxx/xsourcexxxxx/xxxxxxx | 1=xxxx
"""
import argparse
import csv
import datetime
import json
import os
import re
import subprocess
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
LOGS = os.path.join(BASE, 'logs')
JSONL = os.path.join(DATA, 'siteA_records.jsonl')
BACKUP_CSV = os.path.join(DATA, 'rg_contacts_backup.csv')
MAIN_CSV = os.path.join(DATA, 'rg_contacts_main10000.csv')
PURE_CSV = os.path.join(DATA, 'rg_contacts_pure.csv')
HEAD = ['companyxx', 'phone', 'numberxx', 'email', 'datasource', 'xsourcexx', 'xx']
MAX_DAILY_ADD = 10000   # xxxxxxxx(xxxsourcexx, xxxx); 0=xx; xxxxxxxx
BATCH_URLS = 500        # xx SiteA xx URL xx
OSM_CELLS_ROUND = 2     # xx OSM xxx
MAX_ROUNDS = 0          # xxxxxx(0=xx, xxxxxxxxxx)
DRY_WAIT = 300          # xsourcexxxxxxxx(x), xx sitemap/sourcexx
DRY_GIVEUP = 36         # xxxxxxxxxxx(36*300s ≈ 3 xxxxx), xxxxx
SRC = 'SiteA RG xxxx'
SRC_OSM = 'OpenStreetMap POI'
SRC_EP = 'Europages supplier'
SRC_OTV = 'SiteC Maps xxPOI'
SRC_TA = 'SiteF RG xx'
SRC_KP = 'SiteB RG B2Bxx'
SRC_OP = 'SiteE RG xxxx'
OSM_JSONL = os.path.join(DATA, 'osm_records.jsonl')
EP_JSONL = os.path.join(DATA, 'europages_records.jsonl')
OTV_JSONL = os.path.join(DATA, 'siteC_records.jsonl')
TA_JSONL = os.path.join(DATA, 'siteF_records.jsonl')
KP_JSONL = os.path.join(DATA, 'siteB_records.jsonl')
OP_JSONL = os.path.join(DATA, 'siteE_records.jsonl')
SRC_MALL = 'RG xxxxxx'
MALL_JSONL = os.path.join(DATA, 'mall_records.jsonl')
SRC_SITED = 'HelloSiteD biz xx'
SITED_JSONL = os.path.join(DATA, 'siteD_records.jsonl')
SRC_DECO = 'xxx HKDecoman companyx'
DECO_JSONL = os.path.join(DATA, 'deco_records.jsonl')
ING_STATE = os.path.join(DATA, 'state_ingest.json')
EP_LIST_URL = 'https://www.europages.co.uk/companies/hong%20kong.html'
PHONE_RE = re.compile(r'^\+852 [23569]\d{3} \d{4}$')
MAIL_RE = re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')

# xxxx(x build_pure_assoc.py xx)
HF_CAT = [
    (re.compile(r'xx|xx|xx|xx|painting|renovation|construction|contractor|engineering|builder', re.I), 'xxxx'),
    (re.compile(r'mfg|x|manufactur|factory|industrial', re.I), 'mfg'),
    (re.compile(r'xx|xxx|trading|import|export|wholesale', re.I), 'xx'),
    (re.compile(r'xx|xx|shipping|freight|logistics|courier|transport|forwarder', re.I), 'xxxx'),
    (re.compile(r'xx|print|packag|xx', re.I), 'xxxx'),
    (re.compile(r'xx|xx|xx|electric|electronic|machin|xx|automation', re.I), 'xxxx'),
    (re.compile(r'xx|x|food|restaurant|catering|bakery', re.I), 'xxxx'),
    (re.compile(r'xx|xx|xx|garment|textile|apparel|fashion', re.I), 'xxxx'),
    (re.compile(r'xx|jewel|gold|silver', re.I), 'xxxx'),
    (re.compile(r'xx|design|studio', re.I), 'xxxx'),
]

sys.path.insert(0, BASE)
import ban_rules  # noqa: E402
try:
    import phone_e164  # noqa: E402  xxxx: phone E.164 xxxxxxx
except ImportError:
    phone_e164 = None  # phonenumbers xxxxx, xxxxxx


def log(msg):
    print(msg, flush=True)


def namekey(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', (s or '').lower())


def phone8(s):
    d = re.sub(r'\D', '', s or '')
    return d[-8:] if len(d) >= 8 else d


def load_seen():
    """xx+xxx+xx xxxx phonex8x / xxx"""
    phones, names = set(), set()
    for p in (MAIN_CSV, BACKUP_CSV, PURE_CSV):
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                d8 = phone8(r.get('phone', ''))
                if d8:
                    phones.add(d8)
                nk = namekey(r.get('companyxx', ''))
                if nk:
                    names.add(nk)
    return phones, names


def load_pool_keys(paths):
    """xx CSV xxx phonex8x/xxx(xx R2 xxx)"""
    phones, names = set(), set()
    for p in paths:
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                d8 = phone8(r.get('phone', ''))
                if d8:
                    phones.add(d8)
                nk = namekey(r.get('companyxx', ''))
                if nk:
                    names.add(nk)
    return phones, names


def jsonl_count(path):
    return sum(1 for _ in open(path, encoding='utf-8')) if os.path.exists(path) else 0


def run_harvest(args, first_round=False):
    """SiteA xxxxxx(≤batch_urls xxx URL); xxxxx"""
    cmd = [sys.executable, os.path.join(BASE, 'harvest_siteA.py'),
           '--workers', str(args.workers), '--limit', str(args.batch_urls)]
    if args.download and first_round:
        cmd.append('--download-lists')
    if args.proxy:
        cmd.append('--proxy')
    log(f'[xx] SiteA xx ≤{args.batch_urls} xxx URL')
    return subprocess.call(cmd, cwd=BASE)


def run_osm(args):
    """OSM xxxxxx(≤osm_cells_round x); xxxxx"""
    cmd = [sys.executable, os.path.join(BASE, 'harvest_osm.py'),
           '--max-cells', str(args.osm_cells_round)]
    return subprocess.call(cmd, cwd=BASE)


def run_otv():
    """SiteC xxdatax(x release xx, xxxxxxx); xxxxx"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_siteC.py')],
                           cwd=BASE)


def run_ta():
    """SiteF(xxxx, xxxxxx); xxxxx"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_siteF.py'),
                            '--sleep', '1.5'], cwd=BASE)


def run_kp(pages):
    """SiteB(DataDome, Edge xxxxx, xxxx); xxxx pages x; xxxxx"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_siteB.py'),
                            '--max-pages', str(pages), '--sleep', '2.5'], cwd=BASE)


def run_op(pages):
    """SiteE(xx, xxxx); xxxx pages xxxx; xxxxx"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_siteE.py'),
                            '--max-pages', str(pages), '--max-lists', '0',
                            '--sleep', '1.0'], cwd=BASE)


def run_mall():
    """xxxxxx(xx, xxxxx, xxxxxxx, xx state_malls.json); xxxxx"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_malls.py')], cwd=BASE)


def run_siteD(pages):
    """HelloSiteD biz xx(xxx 7890, sitemap 6360 x, xx state_siteD.json); xxxxx"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_siteD.py'),
                            '--workers', '10', '--limit', str(pages)], cwd=BASE)


def run_deco(pages):
    """xxxcompanyx(xxxx: xxxx ID + xxx, phonex SSR xx); xxxxx"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_deco.py'),
                            '--limit', str(pages)], cwd=BASE)


def cat_of(name):
    cat = 'xxxx'
    for pat, c in HF_CAT:
        if pat.search(name):
            cat = c
            break
    return cat


def normalize(rec):
    """SiteA jsonl xx → xxx; xxxxx None"""
    name = (rec.get('name') or '').strip()
    url = (rec.get('url') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not url or len(d8) != 8 or d8[0] not in '23569':
        return None
    emails = [e.strip().lower() for e in (rec.get('emails') or []) if e.strip()]
    email = ''
    for e in emails:
        if MAIL_RE.match(e):
            email = e
            break
    return {'companyxx': name, 'phone': f'+852 {d8[:4]} {d8[4:]}',
            'numberxx': 'xx' if d8[0] in '23' else 'xx',
            'email': email, 'datasource': SRC, 'xsourcexx': url, 'xx': cat_of(name)}


def normalize_osm(rec):
    """OSM jsonl xx → xxx; xxxxx None"""
    name = (rec.get('name') or '').strip()
    key = (rec.get('key') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not key or len(d8) != 8 or d8[0] not in '23569':
        return None
    email = (rec.get('email') or '').strip().lower()
    if email and not MAIL_RE.match(email):
        email = ''
    return {'companyxx': name, 'phone': f'+852 {d8[:4]} {d8[4:]}',
            'numberxx': 'xx' if d8[0] in '23' else 'xx',
            'email': email, 'datasource': SRC_OSM,
            'xsourcexx': f'https://www.openstreetmap.org/{key}',
            'xx': rec.get('osm_cat') or 'xxxx'}


def normalize_ep(rec):
    """Europages jsonl xx → xxx; xxxxx None"""
    name = (rec.get('name') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or len(d8) != 8 or d8[0] not in '23569':
        return None
    email = (rec.get('email') or '').strip().lower()
    if email and not MAIL_RE.match(email):
        email = ''
#
    return {'companyxx': name, 'phone': f'+852 {d8[:4]} {d8[4:]}',
            'numberxx': 'xx' if d8[0] in '23' else 'xx',
            'email': email, 'datasource': SRC_EP,
            'xsourcexx': f'{EP_LIST_URL}#{d8}-{namekey(name)[:24]}',
            'xx': cat_of(name)}


def normalize_otv(rec):
    """SiteC jsonl xx → xxx; xxxxx None"""
    name = (rec.get('name') or '').strip()
    key = (rec.get('key') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not key or len(d8) != 8 or d8[0] not in '23569':
        return None
    email = (rec.get('email') or '').strip().lower()
    if email and not MAIL_RE.match(email):
        email = ''
    pid = key.split('/', 1)[1] if '/' in key else key
    return {'companyxx': name, 'phone': f'+852 {d8[:4]} {d8[4:]}',
            'numberxx': 'xx' if d8[0] in '23' else 'xx',
            'email': email, 'datasource': SRC_OTV,
            'xsourcexx': f'https://siteCmaps.org/place/{pid}',
            'xx': rec.get('otv_cat') or 'xxxx'}


def normalize_ta(rec):
    """SiteF jsonl xx → xxx; xxxxx None"""
    name = (rec.get('name') or '').strip()
    url = (rec.get('url') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not url or len(d8) != 8 or d8[0] not in '23569':
        return None
    email = (rec.get('email') or '').strip().lower()
    if email and not MAIL_RE.match(email):
        email = ''
    return {'companyxx': name, 'phone': f'+852 {d8[:4]} {d8[4:]}',
            'numberxx': 'xx' if d8[0] in '23' else 'xx',
            'email': email, 'datasource': SRC_TA,
            'xsourcexx': url, 'xx': 'xxxx'}


def normalize_kp(rec):
    """SiteB jsonl xx → xxx; xxxxx None"""
    name = (rec.get('name') or '').strip()
    url = (rec.get('url') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not url or len(d8) != 8 or d8[0] not in '23569':
        return None
    desc = (rec.get('desc') or '').strip()
    cat = cat_of(name + ' ' + desc)
    return {'companyxx': name, 'phone': f'+852 {d8[:4]} {d8[4:]}',
            'numberxx': 'xx' if d8[0] in '23' else 'xx',
            'email': '', 'datasource': SRC_KP,
            'xsourcexx': url, 'xx': cat}


def normalize_op(rec):
    """SiteE jsonl xx → xxx; xxxxx None"""
    name = (rec.get('name') or '').strip()
    url = (rec.get('url') or rec.get('key') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not url or len(d8) != 8 or d8[0] not in '23569':
        return None
    email = (rec.get('email') or '').strip().lower()
    if email and not MAIL_RE.match(email):
        email = ''
    raw_cat = (rec.get('cat') or '').strip()
#
    if raw_cat in ('medical', 'law', 'education', 'religion', 'finance', 'association', 'governmentxx', 'parking', 'secretarycompany'):
        cat = raw_cat
    else:
        cat = cat_of(name + ' ' + raw_cat)
    return {'companyxx': name, 'phone': f'+852 {d8[:4]} {d8[4:]}',
            'numberxx': 'xx' if d8[0] in '23' else 'xx',
            'email': email, 'datasource': SRC_OP,
            'xsourcexx': url, 'xx': cat}


def normalize_mall(rec):
    """xxxxxx jsonl xx → xxx; xxxxx None"""
    name = (rec.get('name') or '').strip()
    url = (rec.get('url') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not url or len(d8) != 8 or d8[0] not in '23569':
        return None
    raw_cat = (rec.get('cat') or '').strip()
#
    if raw_cat in ('medical', 'law', 'education', 'religion', 'finance', 'association', 'governmentxx', 'parking', 'secretarycompany'):
        cat = raw_cat
    else:
        cat = cat_of(name + ' ' + raw_cat)
    return {'companyxx': name, 'phone': f'+852 {d8[:4]} {d8[4:]}',
            'numberxx': 'xx' if d8[0] in '23' else 'xx',
            'email': '', 'datasource': SRC_MALL,
            'xsourcexx': url, 'xx': cat}


def normalize_siteD(rec):
    """HelloSiteD biz jsonl xx → xxx; xxxxx None"""
    name = (rec.get('name') or '').strip()
    url = (rec.get('url') or '').strip()
    d8 = phone8(rec.get('phone', ''))
#
    if not name and '/biz/' in url:
        from urllib.parse import unquote
        slug = unquote(url.split('/biz/')[-1]).strip()
#
        import re as _re
        m = _re.match(r'^(.+?)-(xx|xxx|xx|xxx|xx|xx|the region|xx|xxx|xx|xx|xx|xx|xx|xx|xxx|xxx|xx|xx|xx|xx|xx|xxx|xx|xx|xxx|xxxx|xxx|xxx|xx|xx|xxx|xx|xxx|xx|xxx|xxx|xxx|xxx|xx|xxx|xx|xxx|xxx|xxx|xx|xx|xx|xx|xxx|xx|xx|xx|xxx|xx|xx|xx|xx|xxx|xx|xx|xxx|the regionx|xxx|xxx)$', slug)
        name = m.group(1) if m else slug
#
    if not name or not url or len(d8) != 8 or d8[0] not in '23456789':
        return None
    return {'companyxx': name, 'phone': f'+852 {d8[:4]} {d8[4:]}',
            'numberxx': 'xx' if d8[0] in '23' else 'xx',
            'email': '', 'datasource': SRC_SITED,
            'xsourcexx': url, 'xx': cat_of(name)}


def normalize_deco(rec):
    """xxx jsonl xx → xxx; xxxxx None"""
    name = (rec.get('name') or '').strip()
    url = (rec.get('url') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not url or len(d8) != 8 or d8[0] not in '23456789':
        return None
    return {'companyxx': name, 'phone': f'+852 {d8[:4]} {d8[4:]}',
            'numberxx': 'xx' if d8[0] in '23' else 'xx',
            'email': '', 'datasource': SRC_DECO,
            'xsourcexx': url, 'xx': 'xxxx'}


def load_ingest_state():
    if os.path.exists(ING_STATE):
        try:
            with open(ING_STATE, encoding='utf-8') as f:
                st = json.load(f)
                st.setdefault('HF', [])
                st.setdefault('OSM', [])
                st.setdefault('EP', [])
                st.setdefault('OTV', [])
                st.setdefault('TA', [])
                st.setdefault('KP', [])
                st.setdefault('OP', [])
                st.setdefault('SITED', [])
                st.setdefault('DECO', [])
                st.setdefault('REJECT', [])
                return st
        except Exception:
            pass
    return {'HF': [], 'OSM': [], 'EP': [], 'OTV': [], 'TA': [], 'KP': [], 'OP': [],
            'REJECT': []}


def save_ingest_state(st):
    tmp = ING_STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, ING_STATE)


#
ILLEGAL_XLSX_RE = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')


def _clean_cell(v):
    return ILLEGAL_XLSX_RE.sub('', v) if isinstance(v, str) else v


def _clean_row(r):
    return {k: _clean_cell(r.get(k)) for k in HEAD}


def append_rows(rows):
    """xxxxxx csv+xlsx (xx); xx (xxx, xxx)"""
    with open(BACKUP_CSV, encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == HEAD, f'xxxxx: {reader.fieldnames}'
        bak = [_clean_row(r) for r in reader]
    old = len(bak)
    bak += [_clean_row(r) for r in rows]
    tmp = BACKUP_CSV + '.tmp'
    with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=HEAD)
        w.writeheader()
        for r in bak:
            w.writerow({k: r[k] for k in HEAD})
    os.replace(tmp, BACKUP_CSV)
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(HEAD)
    for r in bak:
        ws.append([r[k] for k in HEAD])
    wb.save(BACKUP_CSV.replace('.csv', '.xlsx') + '.tmp')
    os.replace(BACKUP_CSV.replace('.csv', '.xlsx') + '.tmp', BACKUP_CSV.replace('.csv', '.xlsx'))
    return old, len(bak)


def prune_rows(links, logf):
    """xxxx csv+xlsx xxxx「xsourcexx」xx(xx); xxxxxx"""
    with open(BACKUP_CSV, encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        bak = [_clean_row(r) for r in reader]
    keep = [r for r in bak if r['xsourcexx'] not in links]
    removed = len(bak) - len(keep)
    if removed:
        tmp = BACKUP_CSV + '.tmp'
        with open(tmp, 'w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=HEAD)
            w.writeheader()
            for r in keep:
                w.writerow({k: r[k] for k in HEAD})
        os.replace(tmp, BACKUP_CSV)
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = 'contacts'
        ws.append(HEAD)
        for r in keep:
            ws.append([r[k] for k in HEAD])
        xlsx = BACKUP_CSV.replace('.csv', '.xlsx')
        wb.save(xlsx + '.tmp')
        os.replace(xlsx + '.tmp', xlsx)
        logf(f'[xxxx] xxx -> {len(keep)} (-{removed})')
    return removed


def screen_records(recs, norm, seen_keys, seen_ph, seen_nk, batch_ph, batch_nk,
                   reject, quota_left, counted=None):
    """xxfilterxclean: xxx → xx → xx → xxxx。

    recs       : xx (key, rec) xxxx; key xsourcexxxx(HF=URL, OSM/EP=jsonl key)
    seen_keys  : xsourcexxx key xx(xxxx; xxxxx+xxxxx, xxxxxxx)
    reject     : xxxxx「xsourcexx」xx(x key xxxxxx, xx normalize xxxxxx)
    counted    : xxxxxxx x/xx x key(xxxxxxxx); x/xxxx seen_keys
                 → xxxxxxxxxxfilter
    quota_left : xxxx(None=xx); xxxxxxxx seen, xxxxfilter
    xx (added_rows, stats_dict, capped)
    """
    added, dup, mine, bad, rej = [], 0, 0, 0, 0
    mine_samples = []
    capped = False
    if counted is None:
        counted = set()
    for key, rec in recs:
        if not key or key in seen_keys or key in counted:
            continue
        if quota_left is not None and len(added) >= quota_left:
            capped = True
            break   # xxxx: xxxx seen, xxxxfilter
        row = norm(rec)
        if not row:
            bad += 1
            seen_keys.add(key)   # xxxxx(xphone/xxx)xxxxxx, xxxxx
            continue
        if row['xsourcexx'] in reject:
            rej += 1
            seen_keys.add(key)   # xxxxx: xsourcexxxxxxxxx
            continue
        d8, nk = phone8(row['phone']), namekey(row['companyxx'])
        if d8 in seen_ph or d8 in batch_ph or nk in seen_nk or nk in batch_nk:
            dup += 1
            counted.add(key)     # xxxx seen(xxxxxxxfilter), xxxxxxxxx
            continue
        m = ban_rules.is_mine(row['companyxx'], row['email'], row['xsourcexx'], row['xx'])
        if m:
            mine += 1
            counted.add(key)
            if len(mine_samples) < 10:
                mine_samples.append((row['companyxx'][:40], f'{m[0]}|{m[1]}'))
            continue   # xxx seen: xxxxxxxxfilter
        batch_ph.add(d8)
        batch_nk.add(nk)
        added.append(row)
        seen_keys.add(key)   # xxxxxxxxx seen
    return added, {'added': len(added), 'dup': dup, 'mine': mine, 'bad': bad,
                   'reject': rej, 'mine_samples': mine_samples}, capped


def siteA_recs():
    """xx (url, rec): xx(xxx seen_keys/counted; xxxxxxx, xxxxxxx)"""
    if not os.path.exists(JSONL):
        return
    with open(JSONL, encoding='utf-8') as f:
        for line in f:
            try:
                rec = json.loads(line)
            except Exception:
                continue
            u = rec.get('url') or ''
            if u:
                yield u, rec


def jsonl_recs(path):
    """xx (key, rec): xx(xxx seen_keys/counted)"""
    if not os.path.exists(path):
        return
    with open(path, encoding='utf-8') as f:
        for line in f:
            try:
                rec = json.loads(line)
            except Exception:
                continue
            yield rec.get('key') or '', rec


def mall_recs(path=MALL_JSONL):
    """xx (key, rec): xxxxx source|key, xxxxx slug xx"""
    if not os.path.exists(path):
        return
    with open(path, encoding='utf-8') as f:
        for line in f:
            try:
                rec = json.loads(line)
            except Exception:
                continue
            yield f"{rec.get('source', '')}|{rec.get('key') or rec.get('url') or ''}", rec


def siteD_recs(path=SITED_JSONL):
    """xx (key, rec): HelloSiteD biz x, key=xsourcexx(biz URL xx)"""
    if not os.path.exists(path):
        return
    with open(path, encoding='utf-8') as f:
        for line in f:
            try:
                rec = json.loads(line)
            except Exception:
                continue
            yield rec.get('url') or '', rec


def deco_recs(path=DECO_JSONL):
    """xx (key, rec): xxxxxx, key=xsourcexx(/company/{id} xx)"""
    if not os.path.exists(path):
        return
    with open(path, encoding='utf-8') as f:
        for line in f:
            try:
                rec = json.loads(line)
            except Exception:
                continue
            yield rec.get('url') or '', rec


def multi_round_review(all_added, logf):
    """xx: xxxxxxxxxxxxxx, xxxxxx「xsourcexx」xx。

    R1 xxxfilter: ban_rules xxxx(xxxxxxx, xxxxxxx)
    R2 xxxx: xxxxxx + xxxx/xx(xxxxxxxx, xx)
    R3 dataxx: xxxxx + phone/emailxx
    """
    removed = {}   # xsourcexx -> xx

    # ---- R1 xxxfilter ----
    r1 = 0
    for row in all_added:
        key = row['xsourcexx']
        if key in removed:
            continue
        m = ban_rules.is_mine(row['companyxx'], row['email'], row['xsourcexx'], row['xx'])
        if m:
            removed[key] = f'R1xx {m[0]}|{str(m[1])[:40]}'
            r1 += 1
    logf(f'[xxR1] xxxfilter {len(all_added)} x -> x {r1}')

    # ---- R2 xxxx ----
    r2 = 0
    in_d8, in_nk = {}, {}   # xxxx
    for row in all_added:
        key = row['xsourcexx']
        if key in removed:
            continue
        d8, nk = phone8(row['phone']), namekey(row['companyxx'])
        clash = in_d8.get(d8) or in_nk.get(nk)
        if clash:
            removed[key] = f'R2xx xxx {clash[:50]} xx'
            r2 += 1
            continue
        in_d8[d8], in_nk[nk] = key, key
    pool_ph, pool_nk = load_pool_keys((MAIN_CSV, PURE_CSV))
    for row in all_added:
        key = row['xsourcexx']
        if key in removed:
            continue
        d8, nk = phone8(row['phone']), namekey(row['companyxx'])
        if d8 in pool_ph:
            removed[key] = f'R2xx phonexxxx/xx {d8}'
            r2 += 1
        elif nk in pool_nk:
            removed[key] = 'R2xx xxxxxxx/xx'
            r2 += 1
    logf(f'[xxR2] xxxx -> x {r2}')

    # ---- R3 dataxx(x 20261126 xcleanxxxx: xxxx/xxphone/xxx) ----
    r3 = 0
    for row in all_added:
        key = row['xsourcexx']
        if key in removed:
            continue
        nm = row['companyxx'].strip()
        if not (nm and row['xsourcexx'].strip() and row['xx'].strip()):
            removed[key] = 'R3xx xxxx'
            r3 += 1
        elif len(nm) < 2:
            removed[key] = 'R3xx xxxx'
            r3 += 1
        elif re.search(r'\d{8}', nm):
            removed[key] = 'R3xx xxphone'
            r3 += 1
        elif re.search(r'(https?://|www\.|\.com|\.rg\b)', nm, re.I):
            removed[key] = f'R3xx xxxx {nm[:40]}'
            r3 += 1
        elif not PHONE_RE.match(row['phone']):
            removed[key] = f'R3xx phonexx {row["phone"]}'
            r3 += 1
        elif phone_e164 and phone_e164.is_structural_invalid(row['phone']):
#
#
            removed[key] = f'R3xx phoneE164xxxxx {row["phone"]}'
            r3 += 1
        elif row['email'] and not MAIL_RE.match(row['email']):
            removed[key] = f'R3xx emailxx {row["email"]}'
            r3 += 1
    logf(f'[xxR3] dataxx -> x {r3}')

    for key, why in list(removed.items())[:20]:
        logf(f'   x: {key[:66]} <- {why}')
    return set(removed)


def main():
    ap = argparse.ArgumentParser(description='xxxxxxxxxxx')
    ap.add_argument('--workers', type=int, default=25)
    ap.add_argument('--proxy', action='store_true', help='x mihomo xx(7890), xxxxx')
    ap.add_argument('--no-download', dest='download', action='store_false', help='xx sitemap xx')
    ap.add_argument('--dry-run', action='store_true', help='xxxxxx')
    ap.add_argument('--no-db', action='store_true', help='xx D x SQLite xx')
    ap.add_argument('--no-osm', action='store_true', help='xx OpenStreetMap source')
    ap.add_argument('--no-otv', action='store_true', help='xx SiteC xxdataxsource')
    ap.add_argument('--no-ta', action='store_true', help='xx SiteF source')
    ap.add_argument('--no-kp', action='store_true', help='xx SiteB source')
    ap.add_argument('--no-op', action='store_true', help='xx SiteE source')
    ap.add_argument('--kp-pages', type=int, default=120,
                    help='xx SiteB xxxxxx(xx 120)')
    ap.add_argument('--op-pages', type=int, default=400,
                    help='xx SiteE xxxxxxxx(xx 400)')
    ap.add_argument('--with-ep', action='store_true', help='xx Europages xx(xxx: RG xx≈0)')
    ap.add_argument('--max-add', type=int, default=MAX_DAILY_ADD,
                    help='xxxxxxxxxx(xxxsourcexx, xxxxxxxxxsourcex), 0=xx, xx 10000')
    ap.add_argument('--batch-urls', type=int, default=BATCH_URLS,
                    help=f'xx SiteA xxxxxxxx URL, xx {BATCH_URLS}')
    ap.add_argument('--osm-cells-round', type=int, default=OSM_CELLS_ROUND,
                    help=f'xx OSM xxxxxx, xx {OSM_CELLS_ROUND}')
    ap.add_argument('--max-rounds', type=int, default=MAX_ROUNDS,
                    help=f'xxxxxxxx(0=xx, xx {MAX_ROUNDS}; xxxxx, xxxxx/xxxx)')
    ap.add_argument('--dry-wait', type=int, default=DRY_WAIT,
                    help=f'xsourcexxxxxxxxxx, xx {DRY_WAIT}')
    ap.add_argument('--dry-giveup', type=int, default=DRY_GIVEUP,
                    help=f'xxxxxxxxxxxxxx, xx {DRY_GIVEUP}')
    ap.add_argument('--skip-check', action='store_true', help='xxxxx QA xfilterxx(xxx, xxxx)')
#
    ap.add_argument('--max-urls', type=int, default=0, help='(xxxx, xx --batch-urls xx)')
    ap.add_argument('--osm-cells', type=int, default=0, help='(xxxx, xx --osm-cells-round xx)')
    args = ap.parse_args()

    os.makedirs(LOGS, exist_ok=True)
    today = datetime.date.today().isoformat()
    log_path = os.path.join(LOGS, f'grow_{today}.log')

    lines = []

    def log(msg):
        print(msg, flush=True)
        lines.append(msg)

    rc = 0
    try:
#
        if not args.skip_check:
            chk = subprocess.call([sys.executable, os.path.join(BASE, 'qa_screening_check.py'), '--fast'],
                                  cwd=BASE)
            log(f'[xx] QA xfilterxxxx{"xx" if chk == 0 else "xx → xxxxxx"}')
            if chk != 0:
                rc = 2
                raise SystemExit(2)

        seen_ph, seen_nk = load_seen()
        log(f'[xx] xxphone {len(seen_ph)} | xxxxx {len(seen_nk)}')

        st = load_ingest_state()
        hf_done = set(st.get('HF', []))      # xxx(xx/xx)x SiteA URL(xx)
        osm_keys = set(st.get('OSM', []))    # xxxx OSM key(xx)
        ep_keys = set(st.get('EP', []))
        otv_keys = set(st.get('OTV', []))    # xxxx SiteC key(xx)
        ta_keys = set(st.get('TA', []))      # xxxx SiteF key(xx)
        kp_keys = set(st.get('KP', []))      # xxxx SiteB key(xx)
        op_keys = set(st.get('OP', []))      # xxxx SiteE key(xx)
        mall_keys = set(st.get('MALL', []))  # xxxxxxxx key(xx)
        siteD_keys = set(st.get('SITED', []))  # xxxx HelloSiteD biz URL(xx)
        deco_keys = set(st.get('DECO', []))  # xxxxxxx URL(xx)
        reject = set(st.get('REJECT', []))   # xxxxxxsourcexx(xxxx)
        quota = args.max_add if args.max_add > 0 else 10 ** 9
        log(f'[xx] xxxx {args.max_add or "xx"} x(xsourcexx, xxxxxxxx)')
        log(f'[xx] xx SiteA≤{args.batch_urls} URL + OSM≤{args.osm_cells_round} x, '
            f'{"xxxxxxx" if args.max_rounds == 0 else f"xx {args.max_rounds} x"}'
            f', xxxxxx {args.dry_giveup} x/xx {args.dry_wait}s')
        log('[xx] xx: filterxx→xxxxx→xfilter→…→xxxx→xxxx')

        batch_ph, batch_nk = set(), set()    # xxxxxx(xxxxxxxx)
        all_added = []                       # xxxxxxxxx(xxxx)
        hf_counted, osm_counted, ep_counted = set(), set(), set()  # xxxx/xxxxxx
        otv_counted = set()
        ta_counted = set()
        kp_counted = set()
        op_counted = set()
        mall_counted = set()
        siteD_counted = set()
        deco_counted = set()
        hf_dry, osm_dry, rounds_used = False, bool(args.no_osm), 0
        otv_dry = bool(args.no_otv)
        ta_dry = bool(args.no_ta)
        op_dry = bool(getattr(args, 'no_op', False))
        mall_dry = bool(getattr(args, 'no_mall', False))
        siteD_dry = bool(getattr(args, 'no_siteD', False))
        deco_dry = bool(getattr(args, 'no_deco', False))

        def hf_screen(tag):
            """SiteA xxfilterx(xxxx, counted xxxxxxx)"""
            added, stats, capped = screen_records(
                siteA_recs(), normalize, hf_done, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=hf_counted)
            log(f'[filterx-SiteA·{tag}] xxxx {stats["added"]} | xx {stats["dup"]} '
                f'| xx {stats["mine"]} | xx {stats["bad"]} | xxxx {stats["reject"]}'
                + (' | xxxx, xxxxxx' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   x: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['HF'] = list(hf_done)[-200000:]   # xx/xxxxxxxxx(xxxxx)
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[xx] xxx {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def osm_screen(tag):
            added, stats, capped = screen_records(
                jsonl_recs(OSM_JSONL), normalize_osm, osm_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=osm_counted)
            log(f'[filterx-OSM·{tag}] xxxx {stats["added"]} | xx {stats["dup"]} '
                f'| xx {stats["mine"]} | xx {stats["bad"]} | xxxx {stats["reject"]}'
                + (' | xxxx, xxxxxx' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   x: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['OSM'] = list(osm_keys)[-100000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[xx] xxx {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def otv_screen(tag):
            added, stats, capped = screen_records(
                jsonl_recs(OTV_JSONL), normalize_otv, otv_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=otv_counted)
            log(f'[filterx-SiteC·{tag}] xxxx {stats["added"]} | xx {stats["dup"]} '
                f'| xx {stats["mine"]} | xx {stats["bad"]} | xxxx {stats["reject"]}'
                + (' | xxxx, xxxxxx' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   x: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['OTV'] = list(otv_keys)[-500000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[xx] xxx {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def ta_screen(tag):
            added, stats, capped = screen_records(
                jsonl_recs(TA_JSONL), normalize_ta, ta_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=ta_counted)
            log(f'[filterx-TA·{tag}] xxxx {stats["added"]} | xx {stats["dup"]} '
                f'| xx {stats["mine"]} | xx {stats["bad"]} | xxxx {stats["reject"]}'
                + (' | xxxx, xxxxxx' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   x: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['TA'] = list(ta_keys)[-100000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[xx] xxx {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def kp_screen(tag):
            added, stats, capped = screen_records(
                jsonl_recs(KP_JSONL), normalize_kp, kp_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=kp_counted)
            log(f'[filterx-SiteB·{tag}] xxxx {stats["added"]} | xx {stats["dup"]} '
                f'| xx {stats["mine"]} | xx {stats["bad"]} | xxxx {stats["reject"]}'
                + (' | xxxx, xxxxxx' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   x: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['KP'] = list(kp_keys)[-200000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[xx] xxx {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def op_screen(tag):
            added, stats, capped = screen_records(
                jsonl_recs(OP_JSONL), normalize_op, op_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=op_counted)
            log(f'[filterx-SiteE·{tag}] xxxx {stats["added"]} | xx {stats["dup"]} '
                f'| xx {stats["mine"]} | xx {stats["bad"]} | xxxx {stats["reject"]}'
                + (' | xxxx, xxxxxx' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   x: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['OP'] = list(op_keys)[-200000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[xx] xxx {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def mall_screen(tag):
            added, stats, capped = screen_records(
                mall_recs(MALL_JSONL), normalize_mall, mall_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=mall_counted)
            log(f'[filterx-xx·{tag}] xxxx {stats["added"]} | xx {stats["dup"]} '
                f'| xx {stats["mine"]} | xx {stats["bad"]} | xxxx {stats["reject"]}'
                + (' | xxxx, xxxxxx' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   x: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['MALL'] = list(mall_keys)[-100000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[xx] xxx {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def siteD_screen(tag):
            added, stats, capped = screen_records(
                siteD_recs(SITED_JSONL), normalize_siteD, siteD_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=siteD_counted)
            log(f'[filterx-HelloSiteD·{tag}] xxxx {stats["added"]} | xx {stats["dup"]} '
                f'| xx {stats["mine"]} | xx {stats["bad"]} | xxxx {stats["reject"]}'
                + (' | xxxx, xxxxxx' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   x: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['SITED'] = list(siteD_keys)[-100000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[xx] xxx {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def deco_screen(tag):
            added, stats, capped = screen_records(
                deco_recs(DECO_JSONL), normalize_deco, deco_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=deco_counted)
            log(f'[filterx-xxx·{tag}] xxxx {stats["added"]} | xx {stats["dup"]} '
                f'| xx {stats["mine"]} | xx {stats["bad"]} | xxxx {stats["reject"]}'
                + (' | xxxx, xxxxxx' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   x: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['DECO'] = list(deco_keys)[-100000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[xx] xxx {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        hf_dry = False    # SiteA xxxxxxxxxx(xx, xxxxxxxx sitemap)
        osm_dry = bool(args.no_osm)
        kp_dry = bool(getattr(args, 'no_kp', False))
        rounds_used = 0
        dry_retries = 0   # xx「xxxxxxxsourcexx」xx
        met = False
        rnd = 0

        while True:
            # ---- xxxxx: xx → xxxx → xxxxxxxxxx ----
            if len(all_added) >= quota:
                if args.dry_run:
                    met = True
                    log(f'[xx] xx {len(all_added)} xxx, xxxxxx(xxx)')
                    break
                removed = multi_round_review(all_added, log)
                if removed:
                    n = prune_rows(removed, log)
                    reject |= removed
                    st['REJECT'] = list(reject)[-50000:]
                    save_ingest_state(st)
                    log(f'[xx] xx {n} xxxxxxxxx REJECT(xxxx)')
                    all_added = [r for r in all_added if r['xsourcexx'] not in removed]
                else:
                    log('[xx] xxxx(R1xx/R2xx/R3xx)xxxx')
                if len(all_added) >= quota:
                    met = True
                    log(f'[xx] xxx {len(all_added)} x >= xx, xxxx')
                    break
                log(f'[xx] xxxxx {len(all_added)}/{args.max_add} x, xxxxxx')
            if args.max_rounds > 0 and rnd >= args.max_rounds:
                log(f'[xx] xx --max-rounds={args.max_rounds} xxx, xx(xxxx, xxxx)')
                break
            rnd += 1
            rounds_used = rnd
            log(f'===== x {rnd} x xx→filterxclean =====')
            pre_round = len(all_added)
#
            hf_stalled = False
            osm_stalled = bool(args.no_osm) or osm_dry
            otv_stalled = bool(args.no_otv) or otv_dry
            ta_stalled = bool(args.no_ta) or ta_dry
            kp_stalled = bool(getattr(args, 'no_kp', False)) or kp_dry
            op_stalled = bool(getattr(args, 'no_op', False)) or op_dry
            mall_stalled = bool(getattr(args, 'no_mall', False)) or mall_dry
            siteD_stalled = bool(getattr(args, 'no_siteD', False)) or siteD_dry
            deco_stalled = bool(getattr(args, 'no_deco', False)) or deco_dry

            # ---- SiteA: filterxx(xxxxxxxxxx) → xx → filterxx ----
            if len(all_added) < quota and not hf_dry:
                hf_screen('xx')
            if len(all_added) < quota:
                cnt_before = jsonl_count(JSONL)
                hrc = run_harvest(args, first_round=(rnd == 1 or hf_dry))
                if hrc != 0:
                    hf_stalled = True
                    log(f'[SiteA] xxxxxx {hrc}(xxxxxx mihomo xx --proxy xx), xxxx')
                elif jsonl_count(JSONL) == cnt_before and not hf_dry:
                    hf_dry = True
                    log('[SiteA] xxxxxxx(sourcexx)')
                elif jsonl_count(JSONL) == cnt_before:
                    hf_stalled = True
                    log('[SiteA] xxxxxx URL(xxxx)')
                else:
                    hf_dry = False
                    hf_screen('xx')

            # ---- OSM: filterxx → xx → filterxx ----
            if len(all_added) < quota and not osm_dry:
                osm_screen('xx')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(OSM_JSONL)
                    orc = run_osm(args)
                    if orc != 0:
                        osm_stalled = True
                        log(f'[OSM] xxxxxx {orc}(Overpass xxxxx), xxxx')
                    elif jsonl_count(OSM_JSONL) == cnt_before:
                        osm_dry = True
                        osm_stalled = True
                        log('[OSM] xxxxxxx, xsourcexxx')
                    else:
                        osm_screen('xx')

            # ---- SiteC xxdatax(release xxxx, xxxxxxx) ----
            if len(all_added) < quota and not otv_dry:
                otv_screen('xx')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(OTV_JSONL)
                    ovc = run_otv()
                    if ovc != 0:
                        otv_stalled = True
                        log(f'[SiteC] xxxxxx {ovc}, xxxx')
                    elif jsonl_count(OTV_JSONL) == cnt_before:
                        otv_dry = True
                        otv_stalled = True
                        log('[SiteC] x release xxx, xxx')
                    else:
                        otv_screen('xx')

            # ---- SiteF(xxxx, xxxxxx) ----
            if len(all_added) < quota and not ta_dry:
                ta_screen('xx')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(TA_JSONL)
                    tac = run_ta()
                    if tac != 0:
                        ta_stalled = True
                        log(f'[SiteF] xxxxxx {tac}(xxxxx --proxy), xxxx')
                    elif jsonl_count(TA_JSONL) == cnt_before:
                        ta_dry = True
                        ta_stalled = True
                        log('[SiteF] xxx(xxxxxxx)')
                    else:
                        ta_screen('xx')

            # ---- SiteB B2Bxx(DataDome/Edge, xxxx, xxxx kp-pages x) ----
            if len(all_added) < quota and not kp_dry:
                kp_screen('xx')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(KP_JSONL)
                    kpc = run_kp(getattr(args, 'kp_pages', 120))
                    if kpc != 0:
                        kp_stalled = True
                        log(f'[SiteB] xxxxxx {kpc}(DataDome xxxx/xxxx), xxxx')
                    elif jsonl_count(KP_JSONL) == cnt_before:
                        kp_dry = True
                        kp_stalled = True
                        log('[SiteB] xxxxx(xxxxxxxxxx)')
                    else:
                        kp_screen('xx')

            # ---- SiteE B2Bxx(xx, xxxx, xxxx op-pages xxx) ----
            if len(all_added) < quota and not op_dry:
                op_screen('xx')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(OP_JSONL)
                    opc = run_op(getattr(args, 'op_pages', 400))
                    if opc != 0:
                        op_stalled = True
                        log(f'[SiteE] xxxxxx {opc}, xxxx')
                    elif jsonl_count(OP_JSONL) == cnt_before:
                        op_dry = True
                        op_stalled = True
                        log('[SiteE] xxxxx(xxx)')
                    else:
                        op_screen('xx')

            # ---- xxxxxx(xx, xxxxxxx, xx state_malls.json) ----
            if len(all_added) < quota and not mall_dry:
                mall_screen('xx')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(MALL_JSONL)
                    mlc = run_mall()
                    if mlc != 0:
                        mall_stalled = True
                        log(f'[xx] xxxxxx {mlc}, xxxx')
                    elif jsonl_count(MALL_JSONL) == cnt_before:
                        mall_dry = True
                        mall_stalled = True
                        log('[xx] xxxxx(xxxxxxxxx, xxxxxx)')
                    else:
                        mall_screen('xx')

            # ---- HelloSiteD biz xx(xxx, sitemap xx state_siteD.json) ----
            if len(all_added) < quota and not siteD_dry:
                siteD_screen('xx')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(SITED_JSONL)
                    tbc = run_siteD(getattr(args, 'siteD_pages', 120))
                    if tbc != 0:
                        siteD_stalled = True
                        log(f'[HelloSiteD] xxxxxx {tbc}, xxxx')
                    elif jsonl_count(SITED_JSONL) == cnt_before:
                        siteD_dry = True
                        siteD_stalled = True
                        log('[HelloSiteD] sitemap xxx(6360 xxx, sourcexxxxxx)')
                    else:
                        siteD_screen('xx')

            # ---- xxxcompanyx(xxxx, phonex SSR xx, xxxxxx) ----
            if len(all_added) < quota and not deco_dry:
                deco_screen('xx')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(DECO_JSONL)
                    dcc = run_deco(getattr(args, 'deco_pages', 25))
                    if dcc != 0:
                        deco_stalled = True
                        log(f'[xxx] xxxxxx {dcc}, xxxx')
                    elif jsonl_count(DECO_JSONL) == cnt_before:
                        deco_dry = True
                        deco_stalled = True
                        log('[xxx] xxxxxx(xxxxx, xxxxxxxx)')
                    else:
                        deco_screen('xx')

            # ---- Europages xx(xxxxx, xxxxx) ----
            if getattr(args, 'with_ep', False) and len(all_added) < quota:
                epc = subprocess.call([sys.executable, os.path.join(BASE, 'harvest_europages.py')]
                                      + (['--proxy'] if args.proxy else []), cwd=BASE)
                if epc == 0:
                    added, stats, capped = screen_records(
                        jsonl_recs(EP_JSONL), normalize_ep, ep_keys, seen_ph, seen_nk,
                        batch_ph, batch_nk, reject, quota - len(all_added), counted=ep_counted)
                    log(f'[filterx-EP] xxxx {stats["added"]} | xx {stats["dup"]} '
                        f'| xx {stats["mine"]} | xx {stats["bad"]}')
                    if (added or stats['bad']) and not args.dry_run:
                        st['EP'] = list(ep_keys)[-100000:]
                        save_ingest_state(st)
                    if added and not args.dry_run:
                        old, new = append_rows(added)
                        log(f'[xx] xxx {old} -> {new} (+{len(added)})')
                    all_added.extend(added)
                else:
                    log(f'[Europages] xxxxx {epc}(xx: xx mihomo x --proxy xxxx)')

            got = len(all_added) - pre_round

            # ---- xx/xxxxxx ----
            if len(all_added) >= quota:
                continue   # xxxxxxxx
            if got == 0 and hf_stalled and osm_stalled and otv_stalled and ta_stalled and kp_stalled and op_stalled and mall_stalled and siteD_stalled and deco_stalled:
                if args.max_add == 0:
                    log('[xx] xxxxx: xsourcexx, xxxx')
                    break
                dry_retries += 1
                if dry_retries >= args.dry_giveup:
                    log(f'[xx] xx {dry_retries} xxsourcexxx(xxxxxx) → xxxx')
                    rc = 2
                    break
                log(f'[xx] xsourcexxxx {dry_retries}/{args.dry_giveup}, '
                    f'x {args.dry_wait}s xxx(x sitemap/sourcexx)')
                time.sleep(args.dry_wait)
            elif got == 0:
                log('[xx] xxxxxx(xxxfilterxxxxxxx), xxxxxx')
            else:
                dry_retries = 0

        total = len(all_added)
        if args.dry_run:
            verdict = ' — xxxxxx(xxx)'
        elif args.max_add == 0:
            verdict = ' — xxxxxxx(xx/xxxx)'
        elif met:
            verdict = ' — xxxx(xxxx)'
        elif rc == 2:
            verdict = ' — xxxx(xsourcexxxxx, xxxx, xxxx)'
        else:
            verdict = ' — xxxx(xxxx, xxxx, xxxx)'
        log(f'[xx] xx {rounds_used} x, xxxfilterx {total} x{verdict}')

        # ---- xxxxxxx → xx D xdatax ----
        if rc == 0 and not args.dry_run and not args.no_db:
            db_rc = subprocess.call([sys.executable, os.path.join(BASE, 'db_sync.py'), '--prune'],
                                    cwd=BASE)
            log(f'[datax] D x SQLite xx{"xx" if db_rc == 0 else "xx(xxx %d)" % db_rc}')
            if db_rc != 0 and rc == 0:
                rc = 0  # xxxxxxxx CSV xxxx, xxxxx
    except SystemExit:
        raise
    except Exception as e:
        import traceback
        log(f'[xx] {type(e).__name__}: {e}')
        traceback.print_exc()
        rc = 1
    finally:
        with open(log_path, 'a', encoding='utf-8') as f:
            f.write(f'===== {datetime.datetime.now().isoformat()} exit={rc} =====\n')
            f.write('\n'.join(lines) + '\n')
    sys.exit(rc)


if __name__ == '__main__':
    main()
