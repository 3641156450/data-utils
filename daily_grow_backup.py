# -*- coding: utf-8 -*-
"""
daily_grow_backup.py — 每日循环式增量扩备用池（只增备用池, 永不动主表）

核心流程(HR 口径: 循环流水, 直到凑满目标条数):
  起飞前: HR 初筛规则回归自检(不过就不开工)
  循环每一轮:
    1. 先筛存量: 断点积压的未入库记录(含历史雷/重复, 规则更新后自动重筛)
    2. 不够目标 → 再采集一批: HotFrog ≤--batch-urls 个未采 URL(ALTCHA 自动破解+TLS 伪装)
                 → HotFrog 采尽后转 OpenStreetMap ≤--osm-cells-round 格(直连零反爬)
    3. 筛选和清洗: 字段规范化 → 三重查重(电话+名字键) → 禁雷过滤(ban_rules)
    4. 批次入库备用池 CSV(原子追加, 断点记 state)
    5. 不够目标条数 → 回到 1 继续采(无限轮, 不许自行放弃)
  终审(凑满即审, 达标门禁):
    R1 禁雷复筛 / R2 查重复核(内部重复+对照主表纯池) / R3 数据质量
    不合格条目从备用池剔除并按「来源链接」记 REJECT(不再重试)
    终审剔除后不足目标 → 回炉继续采集补差额, 直到终审后达标
  达标且条件符合 → 同步进 D 盘 SQLite 数据库(db_sync.py --prune, 幂等)
  全源枯竭: 每隔 --dry-wait 秒重试(刷新 sitemap 期待新数据), 连续
  --dry-giveup 轮零进展才以失败退出(物理无新数据, 如实报 rc=2)

幂等与断点(state_ingest.json):
  HF/OSM/EP   = 已处理完的源内 key(入库成功 或 结构性无效如无电话页)
  REJECT      = 终审淘汰的「来源链接」(筛查环节按链接核对, 三源键型统一)
  雷/重复记录不记 seen: 未来规则增强后自动重筛

用法:
  python daily_grow_backup.py                     # 完整循环(目标 1 万条/次)
  python daily_grow_backup.py --max-add 0         # 不限额, 采尽所有源
  python daily_grow_backup.py --max-add 100 --batch-urls 30 --osm-cells-round 1   # 小步测试
  python daily_grow_backup.py --no-download       # 跳过 sitemap 刷新
  python daily_grow_backup.py --proxy             # 被限流时走 mihomo 代理(7890)
  python daily_grow_backup.py --dry-run           # 演练: 只报告不入库
  python daily_grow_backup.py --no-osm            # 跳过 OSM 源
  python daily_grow_backup.py --with-ep           # 启用 Europages 探针(默认关)

退出码: 0=达标成功(不限模式为采尽收工) | 2=自检失败/全源枯竭凑不满/采集器最终失败 | 1=内部异常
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
JSONL = os.path.join(DATA, 'hotfrog_records.jsonl')
BACKUP_CSV = os.path.join(DATA, 'hk_contacts_backup.csv')
MAIN_CSV = os.path.join(DATA, 'hk_contacts_main10000.csv')
PURE_CSV = os.path.join(DATA, 'hk_contacts_pure.csv')
HEAD = ['公司名稱', '電話', '號碼類型', '郵箱', '數據源', '來源鏈接', '類別']
MAX_DAILY_ADD = 10000   # 每次运行新增目标(跨全部源合计, 必须凑满); 0=不限; 备用池本身无上限
BATCH_URLS = 500        # 每轮 HotFrog 采集 URL 上限
OSM_CELLS_ROUND = 2     # 每轮 OSM 网格数
MAX_ROUNDS = 0          # 循环轮数上限(0=无限, 只受枯竭重试上限约束)
DRY_WAIT = 300          # 全源枯竭后的重试间隔(秒), 等待 sitemap/源更新
DRY_GIVEUP = 36         # 连续整轮零进展次数上限(36*300s ≈ 3 小时纯等待), 到顶报失败
SRC = 'HotFrog HK 商户目录'
SRC_OSM = 'OpenStreetMap POI'
SRC_EP = 'Europages 供应商'
SRC_OTV = 'Overture Maps 开放POI'
SRC_TA = 'TripAdvisor HK 商户'
SRC_KP = 'Kompass HK B2B名录'
SRC_OP = 'Opendi HK 商户目录'
OSM_JSONL = os.path.join(DATA, 'osm_records.jsonl')
EP_JSONL = os.path.join(DATA, 'europages_records.jsonl')
OTV_JSONL = os.path.join(DATA, 'overture_records.jsonl')
TA_JSONL = os.path.join(DATA, 'tripadvisor_records.jsonl')
KP_JSONL = os.path.join(DATA, 'kompass_records.jsonl')
OP_JSONL = os.path.join(DATA, 'opendi_records.jsonl')
SRC_MALL = 'HK 商场店铺目录'
MALL_JSONL = os.path.join(DATA, 'mall_records.jsonl')
SRC_TOBY = 'HelloToby biz 商户'
TOBY_JSONL = os.path.join(DATA, 'toby_records.jsonl')
SRC_DECO = '裝修佬 HKDecoman 公司库'
DECO_JSONL = os.path.join(DATA, 'deco_records.jsonl')
ING_STATE = os.path.join(DATA, 'state_ingest.json')
EP_LIST_URL = 'https://www.europages.co.uk/companies/hong%20kong.html'
PHONE_RE = re.compile(r'^\+852 [23569]\d{3} \d{4}$')
MAIL_RE = re.compile(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')

# 类别映射(与 build_pure_assoc.py 一致)
HF_CAT = [
    (re.compile(r'工程|建築|裝修|土木|painting|renovation|construction|contractor|engineering|builder', re.I), '建筑工程'),
    (re.compile(r'製造|廠|manufactur|factory|industrial', re.I), '制造'),
    (re.compile(r'貿易|進出口|trading|import|export|wholesale', re.I), '贸易'),
    (re.compile(r'貨運|物流|shipping|freight|logistics|courier|transport|forwarder', re.I), '物流运输'),
    (re.compile(r'印刷|print|packag|包裝', re.I), '印刷包装'),
    (re.compile(r'電子|電器|機電|electric|electronic|machin|機械|automation', re.I), '电子机电'),
    (re.compile(r'食品|餐|food|restaurant|catering|bakery', re.I), '餐饮食品'),
    (re.compile(r'成衣|製衣|紡織|garment|textile|apparel|fashion', re.I), '服装纺织'),
    (re.compile(r'珠寶|jewel|gold|silver', re.I), '珠宝首饰'),
    (re.compile(r'設計|design|studio', re.I), '设计服务'),
]

sys.path.insert(0, BASE)
import ban_rules  # noqa: E402
try:
    import phone_e164  # noqa: E402  同行经验: 电话 E.164 结构性无效校验
except ImportError:
    phone_e164 = None  # phonenumbers 未装时降级, 不影响主流程


def log(msg):
    print(msg, flush=True)


def namekey(s):
    return re.sub(r'[^a-z0-9\u4e00-\u9fff]', '', (s or '').lower())


def phone8(s):
    d = re.sub(r'\D', '', s or '')
    return d[-8:] if len(d) >= 8 else d


def load_seen():
    """主表+备用池+纯池 全部已有 电话尾8位 / 名字键"""
    phones, names = set(), set()
    for p in (MAIN_CSV, BACKUP_CSV, PURE_CSV):
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                d8 = phone8(r.get('電話', ''))
                if d8:
                    phones.add(d8)
                nk = namekey(r.get('公司名稱', ''))
                if nk:
                    names.add(nk)
    return phones, names


def load_pool_keys(paths):
    """指定 CSV 集合的 电话尾8位/名字键(终审 R2 对照用)"""
    phones, names = set(), set()
    for p in paths:
        if not os.path.exists(p):
            continue
        with open(p, encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                d8 = phone8(r.get('電話', ''))
                if d8:
                    phones.add(d8)
                nk = namekey(r.get('公司名稱', ''))
                if nk:
                    names.add(nk)
    return phones, names


def jsonl_count(path):
    return sum(1 for _ in open(path, encoding='utf-8')) if os.path.exists(path) else 0


def run_harvest(args, first_round=False):
    """HotFrog 断点续采一批(≤batch_urls 个未采 URL); 返回退出码"""
    cmd = [sys.executable, os.path.join(BASE, 'harvest_hotfrog.py'),
           '--workers', str(args.workers), '--limit', str(args.batch_urls)]
    if args.download and first_round:
        cmd.append('--download-lists')
    if args.proxy:
        cmd.append('--proxy')
    log(f'[采集] HotFrog 本批 ≤{args.batch_urls} 个未采 URL')
    return subprocess.call(cmd, cwd=BASE)


def run_osm(args):
    """OSM 断点续采一批(≤osm_cells_round 格); 返回退出码"""
    cmd = [sys.executable, os.path.join(BASE, 'harvest_osm.py'),
           '--max-cells', str(args.osm_cells_round)]
    return subprocess.call(cmd, cwd=BASE)


def run_otv():
    """Overture 开放数据集(按 release 断点, 同版本只采一次); 返回退出码"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_overture.py')],
                           cwd=BASE)


def run_ta():
    """TripAdvisor(断点续采, 末页空页判定); 返回退出码"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_tripadvisor.py'),
                            '--sleep', '1.5'], cwd=BASE)


def run_kp(pages):
    """Kompass(DataDome, Edge 有头过挑战, 队列断点); 每次推进 pages 页; 返回退出码"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_kompass.py'),
                            '--max-pages', str(pages), '--sleep', '2.5'], cwd=BASE)


def run_op(pages):
    """Opendi(直连, 队列断点); 每次推进 pages 个详情页; 返回退出码"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_opendi.py'),
                            '--max-pages', str(pages), '--max-lists', '0',
                            '--sleep', '1.0'], cwd=BASE)


def run_mall():
    """商场店铺目录(直连, 无代理依赖, 适配表式多商场, 断点 state_malls.json); 返回退出码"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_malls.py')], cwd=BASE)


def run_toby(pages):
    """HelloToby biz 商户(走代理 7890, sitemap 6360 页, 断点 state_toby.json); 返回退出码"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_toby.py'),
                            '--workers', '10', '--limit', str(pages)], cwd=BASE)


def run_deco(pages):
    """裝修佬公司库(探针模式: 列表发现 ID + 详情页, 电话栏 SSR 偶发); 返回退出码"""
    return subprocess.call([sys.executable, os.path.join(BASE, 'harvest_deco.py'),
                            '--limit', str(pages)], cwd=BASE)


def cat_of(name):
    cat = '商贸服务'
    for pat, c in HF_CAT:
        if pat.search(name):
            cat = c
            break
    return cat


def normalize(rec):
    """HotFrog jsonl 记录 → 标准行; 不合法返回 None"""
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
    return {'公司名稱': name, '電話': f'+852 {d8[:4]} {d8[4:]}',
            '號碼類型': '固话' if d8[0] in '23' else '手机',
            '郵箱': email, '數據源': SRC, '來源鏈接': url, '類別': cat_of(name)}


def normalize_osm(rec):
    """OSM jsonl 记录 → 标准行; 不合法返回 None"""
    name = (rec.get('name') or '').strip()
    key = (rec.get('key') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not key or len(d8) != 8 or d8[0] not in '23569':
        return None
    email = (rec.get('email') or '').strip().lower()
    if email and not MAIL_RE.match(email):
        email = ''
    return {'公司名稱': name, '電話': f'+852 {d8[:4]} {d8[4:]}',
            '號碼類型': '固话' if d8[0] in '23' else '手机',
            '郵箱': email, '數據源': SRC_OSM,
            '來源鏈接': f'https://www.openstreetmap.org/{key}',
            '類別': rec.get('osm_cat') or '商贸服务'}


def normalize_ep(rec):
    """Europages jsonl 记录 → 标准行; 不合法返回 None"""
    name = (rec.get('name') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or len(d8) != 8 or d8[0] not in '23569':
        return None
    email = (rec.get('email') or '').strip().lower()
    if email and not MAIL_RE.match(email):
        email = ''
    # EP 所有记录同一列表页, 用 #尾8位-名字键 锚点保证 DB link 唯一
    return {'公司名稱': name, '電話': f'+852 {d8[:4]} {d8[4:]}',
            '號碼類型': '固话' if d8[0] in '23' else '手机',
            '郵箱': email, '數據源': SRC_EP,
            '來源鏈接': f'{EP_LIST_URL}#{d8}-{namekey(name)[:24]}',
            '類別': cat_of(name)}


def normalize_otv(rec):
    """Overture jsonl 记录 → 标准行; 不合法返回 None"""
    name = (rec.get('name') or '').strip()
    key = (rec.get('key') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not key or len(d8) != 8 or d8[0] not in '23569':
        return None
    email = (rec.get('email') or '').strip().lower()
    if email and not MAIL_RE.match(email):
        email = ''
    pid = key.split('/', 1)[1] if '/' in key else key
    return {'公司名稱': name, '電話': f'+852 {d8[:4]} {d8[4:]}',
            '號碼類型': '固话' if d8[0] in '23' else '手机',
            '郵箱': email, '數據源': SRC_OTV,
            '來源鏈接': f'https://overturemaps.org/place/{pid}',
            '類別': rec.get('otv_cat') or '商贸服务'}


def normalize_ta(rec):
    """TripAdvisor jsonl 记录 → 标准行; 不合法返回 None"""
    name = (rec.get('name') or '').strip()
    url = (rec.get('url') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not url or len(d8) != 8 or d8[0] not in '23569':
        return None
    email = (rec.get('email') or '').strip().lower()
    if email and not MAIL_RE.match(email):
        email = ''
    return {'公司名稱': name, '電話': f'+852 {d8[:4]} {d8[4:]}',
            '號碼類型': '固话' if d8[0] in '23' else '手机',
            '郵箱': email, '數據源': SRC_TA,
            '來源鏈接': url, '類別': '餐饮食品'}


def normalize_kp(rec):
    """Kompass jsonl 记录 → 标准行; 不合法返回 None"""
    name = (rec.get('name') or '').strip()
    url = (rec.get('url') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not url or len(d8) != 8 or d8[0] not in '23569':
        return None
    desc = (rec.get('desc') or '').strip()
    cat = cat_of(name + ' ' + desc)
    return {'公司名稱': name, '電話': f'+852 {d8[:4]} {d8[4:]}',
            '號碼類型': '固话' if d8[0] in '23' else '手机',
            '郵箱': '', '數據源': SRC_KP,
            '來源鏈接': url, '類別': cat}


def normalize_op(rec):
    """Opendi jsonl 记录 → 标准行; 不合法返回 None"""
    name = (rec.get('name') or '').strip()
    url = (rec.get('url') or rec.get('key') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not url or len(d8) != 8 or d8[0] not in '23569':
        return None
    email = (rec.get('email') or '').strip().lower()
    if email and not MAIL_RE.match(email):
        email = ''
    raw_cat = (rec.get('cat') or '').strip()
    # Opendi 采集器已把英文禁行业分类映射成中文标记词, 直接透传(不进 cat_of 冲掉)
    if raw_cat in ('医疗', '法律', '教育', '宗教', '金融', '協會', '政府机构', '停车场', '秘书公司'):
        cat = raw_cat
    else:
        cat = cat_of(name + ' ' + raw_cat)
    return {'公司名稱': name, '電話': f'+852 {d8[:4]} {d8[4:]}',
            '號碼類型': '固话' if d8[0] in '23' else '手机',
            '郵箱': email, '數據源': SRC_OP,
            '來源鏈接': url, '類別': cat}


def normalize_mall(rec):
    """商场店铺目录 jsonl 记录 → 标准行; 不合法返回 None"""
    name = (rec.get('name') or '').strip()
    url = (rec.get('url') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not url or len(d8) != 8 or d8[0] not in '23569':
        return None
    raw_cat = (rec.get('cat') or '').strip()
    # 商场分类是英文, 走 cat_of 映射; 中文禁行业标记词直接透传(同 Opendi 模式)
    if raw_cat in ('医疗', '法律', '教育', '宗教', '金融', '協會', '政府机构', '停车场', '秘书公司'):
        cat = raw_cat
    else:
        cat = cat_of(name + ' ' + raw_cat)
    return {'公司名稱': name, '電話': f'+852 {d8[:4]} {d8[4:]}',
            '號碼類型': '固话' if d8[0] in '23' else '手机',
            '郵箱': '', '數據源': SRC_MALL,
            '來源鏈接': url, '類別': cat}


def normalize_toby(rec):
    """HelloToby biz jsonl 记录 → 标准行; 不合法返回 None"""
    name = (rec.get('name') or '').strip()
    url = (rec.get('url') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    # 2026-11-29 修复: 旧采集器 title 带属性导致 name 全空; 从 URL slug 反解店名兜底
    if not name and '/biz/' in url:
        from urllib.parse import unquote
        slug = unquote(url.split('/biz/')[-1]).strip()
        # slug 形如 Tivo-中環 / merhaba-by-pasha-尖沙咀, 去掉尾部 -地区 段
        import re as _re
        m = _re.match(r'^(.+?)-(中環|尖沙咀|灣仔|銅鑼灣|旺角|九龍|香港|新界|將軍澳|屯門|元朗|沙田|大埔|荃灣|葵涌|深水埗|油麻地|佐敦|金鐘|上環|西環|北角|鰂魚涌|太古|柴灣|筲箕灣|堅尼地城|薄扶林|跑馬地|大坑|天后|炮台山|北角|土瓜灣|紅磡|何文田|九龍城|黃大仙|鑽石山|觀塘|牛頭角|藍田|秀茂坪|將軍澳|調景嶺|坑口|寶琳|青衣|東涌|天水圍|粉嶺|上水|大埔|馬鞍山|火炭|禾輋|荔景|美孚|長沙灣|太子|彩虹|黃竹坑|香港仔|鴨脷洲|薄扶林)$', slug)
        name = m.group(1) if m else slug
    # 2026-11-29 修复: 香港电话首位含 4/7/8
    if not name or not url or len(d8) != 8 or d8[0] not in '23456789':
        return None
    return {'公司名稱': name, '電話': f'+852 {d8[:4]} {d8[4:]}',
            '號碼類型': '固话' if d8[0] in '23' else '手机',
            '郵箱': '', '數據源': SRC_TOBY,
            '來源鏈接': url, '類別': cat_of(name)}


def normalize_deco(rec):
    """裝修佬 jsonl 记录 → 标准行; 不合法返回 None"""
    name = (rec.get('name') or '').strip()
    url = (rec.get('url') or '').strip()
    d8 = phone8(rec.get('phone', ''))
    if not name or not url or len(d8) != 8 or d8[0] not in '23456789':
        return None
    return {'公司名稱': name, '電話': f'+852 {d8[:4]} {d8[4:]}',
            '號碼類型': '固话' if d8[0] in '23' else '手机',
            '郵箱': '', '數據源': SRC_DECO,
            '來源鏈接': url, '類別': '建筑工程'}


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
                st.setdefault('TOBY', [])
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


# openpyxl 禁写的控制字符(允许 \t \n \r); 入库前统一清洗, 防 IllegalCharacterError
ILLEGAL_XLSX_RE = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')


def _clean_cell(v):
    return ILLEGAL_XLSX_RE.sub('', v) if isinstance(v, str) else v


def _clean_row(r):
    return {k: _clean_cell(r.get(k)) for k in HEAD}


def append_rows(rows):
    """追加到备用池 csv+xlsx (原子); 返回 (旧总数, 新总数)"""
    with open(BACKUP_CSV, encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == HEAD, f'表头不一致: {reader.fieldnames}'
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
    """从备用池 csv+xlsx 剔除指定「来源链接」的行(原子); 返回删除条数"""
    with open(BACKUP_CSV, encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        bak = [_clean_row(r) for r in reader]
    keep = [r for r in bak if r['來源鏈接'] not in links]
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
        logf(f'[终审剔除] 备用池 -> {len(keep)} (-{removed})')
    return removed


def screen_records(recs, norm, seen_keys, seen_ph, seen_nk, batch_ph, batch_nk,
                   reject, quota_left, counted=None):
    """通用筛选清洗: 规范化 → 查重 → 禁雷 → 限额截断。

    recs       : 产出 (key, rec) 的迭代器; key 是源内唯一键(HF=URL, OSM/EP=jsonl key)
    seen_keys  : 本源已处理 key 集合(原地追加; 含入库成功+结构性无效, 调用方负责写盘)
    reject     : 终审淘汰的「来源链接」集合(与 key 键型可能不同, 故在 normalize 后按链接核对)
    counted    : 本次运行内已判 雷/重复 的 key(避免逐轮重复计数); 雷/重复不记 seen_keys
                 → 未来规则增强后自动重筛
    quota_left : 剩余额度(None=不限); 截断处的记录不记 seen, 下轮继续筛
    返回 (added_rows, stats_dict, capped)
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
            break   # 额度用尽: 剩余不记 seen, 下轮继续筛
        row = norm(rec)
        if not row:
            bad += 1
            seen_keys.add(key)   # 结构性无效(无电话/无名称)永无翻案可能, 标记已处理
            continue
        if row['來源鏈接'] in reject:
            rej += 1
            seen_keys.add(key)   # 终审已淘汰: 三源键型统一按链接核对
            continue
        d8, nk = phone8(row['電話']), namekey(row['公司名稱'])
        if d8 in seen_ph or d8 in batch_ph or nk in seen_nk or nk in batch_nk:
            dup += 1
            counted.add(key)     # 重复不记 seen(池子变化后可重筛), 但本轮内不重复计数
            continue
        m = ban_rules.is_mine(row['公司名稱'], row['郵箱'], row['來源鏈接'], row['類別'])
        if m:
            mine += 1
            counted.add(key)
            if len(mine_samples) < 10:
                mine_samples.append((row['公司名稱'][:40], f'{m[0]}|{m[1]}'))
            continue   # 雷不记 seen: 未来规则增强可重筛
        batch_ph.add(d8)
        batch_nk.add(nk)
        added.append(row)
        seen_keys.add(key)   # 只有入库成功的才记 seen
    return added, {'added': len(added), 'dup': dup, 'mine': mine, 'bad': bad,
                   'reject': rej, 'mine_samples': mine_samples}, capped


def hotfrog_recs():
    """产出 (url, rec): 全量(幂等靠 seen_keys/counted; 存量优先于新采, 文件序即时间序)"""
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
    """产出 (key, rec): 全量(幂等靠 seen_keys/counted)"""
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
    """产出 (key, rec): 商场复合键 source|key, 防不同商场 slug 撞车"""
    if not os.path.exists(path):
        return
    with open(path, encoding='utf-8') as f:
        for line in f:
            try:
                rec = json.loads(line)
            except Exception:
                continue
            yield f"{rec.get('source', '')}|{rec.get('key') or rec.get('url') or ''}", rec


def toby_recs(path=TOBY_JSONL):
    """产出 (key, rec): HelloToby biz 页, key=来源链接(biz URL 唯一)"""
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
    """产出 (key, rec): 裝修佬详情页, key=来源链接(/company/{id} 唯一)"""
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
    """终审: 对本次新增记录做三轮独立审查, 返回应剔除的「来源链接」集合。

    R1 禁雷复筛: ban_rules 独立复核(与入库时同引擎, 防瞬时状态污染)
    R2 查重复核: 本轮内部重复 + 对照主表/纯池(备用池已含新增行, 不比)
    R3 数据质量: 字段完整性 + 电话/邮箱格式
    """
    removed = {}   # 来源链接 -> 原因

    # ---- R1 禁雷复筛 ----
    r1 = 0
    for row in all_added:
        key = row['來源鏈接']
        if key in removed:
            continue
        m = ban_rules.is_mine(row['公司名稱'], row['郵箱'], row['來源鏈接'], row['類別'])
        if m:
            removed[key] = f'R1禁雷 {m[0]}|{str(m[1])[:40]}'
            r1 += 1
    logf(f'[审查R1] 禁雷复筛 {len(all_added)} 条 -> 剔 {r1}')

    # ---- R2 查重复核 ----
    r2 = 0
    in_d8, in_nk = {}, {}   # 本轮内部
    for row in all_added:
        key = row['來源鏈接']
        if key in removed:
            continue
        d8, nk = phone8(row['電話']), namekey(row['公司名稱'])
        clash = in_d8.get(d8) or in_nk.get(nk)
        if clash:
            removed[key] = f'R2查重 与本轮 {clash[:50]} 冲突'
            r2 += 1
            continue
        in_d8[d8], in_nk[nk] = key, key
    pool_ph, pool_nk = load_pool_keys((MAIN_CSV, PURE_CSV))
    for row in all_added:
        key = row['來源鏈接']
        if key in removed:
            continue
        d8, nk = phone8(row['電話']), namekey(row['公司名稱'])
        if d8 in pool_ph:
            removed[key] = f'R2查重 电话已在主表/纯池 {d8}'
            r2 += 1
        elif nk in pool_nk:
            removed[key] = 'R2查重 名字键已在主表/纯池'
            r2 += 1
    logf(f'[审查R2] 查重复核 -> 剔 {r2}')

    # ---- R3 数据质量(含 20261126 大清洗沉淀口径: 名嵌网址/名含电话/过短名) ----
    r3 = 0
    for row in all_added:
        key = row['來源鏈接']
        if key in removed:
            continue
        nm = row['公司名稱'].strip()
        if not (nm and row['來源鏈接'].strip() and row['類別'].strip()):
            removed[key] = 'R3质量 字段缺失'
            r3 += 1
        elif len(nm) < 2:
            removed[key] = 'R3质量 名字过短'
            r3 += 1
        elif re.search(r'\d{8}', nm):
            removed[key] = 'R3质量 名含电话'
            r3 += 1
        elif re.search(r'(https?://|www\.|\.com|\.hk\b)', nm, re.I):
            removed[key] = f'R3质量 名嵌网址 {nm[:40]}'
            r3 += 1
        elif not PHONE_RE.match(row['電話']):
            removed[key] = f'R3质量 电话格式 {row["電話"]}'
            r3 += 1
        elif phone_e164 and phone_e164.is_structural_invalid(row['電話']):
            # 同行经验固化: E.164 结构性无效(parse失败/号段长度不可能)才剔。
            # possible_only(号段存疑)放行只标记, 保护已全绿数据(实测误伤面 0)。
            removed[key] = f'R3质量 电话E164结构性无效 {row["電話"]}'
            r3 += 1
        elif row['郵箱'] and not MAIL_RE.match(row['郵箱']):
            removed[key] = f'R3质量 邮箱格式 {row["郵箱"]}'
            r3 += 1
    logf(f'[审查R3] 数据质量 -> 剔 {r3}')

    for key, why in list(removed.items())[:20]:
        logf(f'   剔: {key[:66]} <- {why}')
    return set(removed)


def main():
    ap = argparse.ArgumentParser(description='每日循环式增量扩备用池')
    ap.add_argument('--workers', type=int, default=25)
    ap.add_argument('--proxy', action='store_true', help='走 mihomo 代理(7890), 被限流时用')
    ap.add_argument('--no-download', dest='download', action='store_false', help='跳过 sitemap 刷新')
    ap.add_argument('--dry-run', action='store_true', help='只报告不入库')
    ap.add_argument('--no-db', action='store_true', help='跳过 D 盘 SQLite 同步')
    ap.add_argument('--no-osm', action='store_true', help='跳过 OpenStreetMap 源')
    ap.add_argument('--no-otv', action='store_true', help='跳过 Overture 开放数据集源')
    ap.add_argument('--no-ta', action='store_true', help='跳过 TripAdvisor 源')
    ap.add_argument('--no-kp', action='store_true', help='跳过 Kompass 源')
    ap.add_argument('--no-op', action='store_true', help='跳过 Opendi 源')
    ap.add_argument('--kp-pages', type=int, default=120,
                    help='每轮 Kompass 采集推进页数(默认 120)')
    ap.add_argument('--op-pages', type=int, default=400,
                    help='每轮 Opendi 采集推进详情页数(默认 400)')
    ap.add_argument('--with-ep', action='store_true', help='启用 Europages 探针(默认关: HK 产出≈0)')
    ap.add_argument('--max-add', type=int, default=MAX_DAILY_ADD,
                    help='本次运行新增目标条数(跨全部源合计, 循环采集直到凑满或源尽), 0=不限, 默认 10000')
    ap.add_argument('--batch-urls', type=int, default=BATCH_URLS,
                    help=f'每轮 HotFrog 最多采多少个未采 URL, 默认 {BATCH_URLS}')
    ap.add_argument('--osm-cells-round', type=int, default=OSM_CELLS_ROUND,
                    help=f'每轮 OSM 最多扫多少格, 默认 {OSM_CELLS_ROUND}')
    ap.add_argument('--max-rounds', type=int, default=MAX_ROUNDS,
                    help=f'采集循环轮数上限(0=无限, 默认 {MAX_ROUNDS}; 只防死循环, 正常靠凑满/枯竭退出)')
    ap.add_argument('--dry-wait', type=int, default=DRY_WAIT,
                    help=f'全源枯竭后的重试间隔秒数, 默认 {DRY_WAIT}')
    ap.add_argument('--dry-giveup', type=int, default=DRY_GIVEUP,
                    help=f'连续整轮零进展多少次后报失败, 默认 {DRY_GIVEUP}')
    ap.add_argument('--skip-check', action='store_true', help='跳过起飞前 HR 初筛自检(应急用, 默认必检)')
    # 兼容旧参数(避免旧调用报错; 行为由新参数接管)
    ap.add_argument('--max-urls', type=int, default=0, help='(兼容旧版, 已由 --batch-urls 接管)')
    ap.add_argument('--osm-cells', type=int, default=0, help='(兼容旧版, 已由 --osm-cells-round 接管)')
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
        # 起飞前自检: HR 初筛规则回归测试不过就不开工(防坏规则污染备用池)
        if not args.skip_check:
            chk = subprocess.call([sys.executable, os.path.join(BASE, 'hr_screening_check.py'), '--fast'],
                                  cwd=BASE)
            log(f'[自检] HR 初筛规则回归{"通过" if chk == 0 else "失败 → 中止本次入库"}')
            if chk != 0:
                rc = 2
                raise SystemExit(2)

        seen_ph, seen_nk = load_seen()
        log(f'[基线] 已见电话 {len(seen_ph)} | 已见名字键 {len(seen_nk)}')

        st = load_ingest_state()
        hf_done = set(st.get('HF', []))      # 已处理(入库/无效)的 HotFrog URL(断点)
        osm_keys = set(st.get('OSM', []))    # 已处理的 OSM key(断点)
        ep_keys = set(st.get('EP', []))
        otv_keys = set(st.get('OTV', []))    # 已处理的 Overture key(断点)
        ta_keys = set(st.get('TA', []))      # 已处理的 TripAdvisor key(断点)
        kp_keys = set(st.get('KP', []))      # 已处理的 Kompass key(断点)
        op_keys = set(st.get('OP', []))      # 已处理的 Opendi key(断点)
        mall_keys = set(st.get('MALL', []))  # 已处理的商场记录 key(断点)
        toby_keys = set(st.get('TOBY', []))  # 已处理的 HelloToby biz URL(断点)
        deco_keys = set(st.get('DECO', []))  # 已处理的裝修佬 URL(断点)
        reject = set(st.get('REJECT', []))   # 终审淘汰的来源链接(不再入库)
        quota = args.max_add if args.max_add > 0 else 10 ** 9
        log(f'[目标] 本次新增 {args.max_add or "不限"} 条(跨源合计, 备用池本身无上限)')
        log(f'[循环] 每轮 HotFrog≤{args.batch_urls} URL + OSM≤{args.osm_cells_round} 格, '
            f'{"无限轮直到凑满" if args.max_rounds == 0 else f"最多 {args.max_rounds} 轮"}'
            f', 枯竭重试上限 {args.dry_giveup} 次/间隔 {args.dry_wait}s')
        log('[循环] 流水: 筛存量→不足再采集→再筛→…→多轮审查→达标写库')

        batch_ph, batch_nk = set(), set()    # 本次运行累计(防运行内跨批重复)
        all_added = []                       # 本次运行全部入库行(终审对象)
        hf_counted, osm_counted, ep_counted = set(), set(), set()  # 运行内雷/重复去重计数
        otv_counted = set()
        ta_counted = set()
        kp_counted = set()
        op_counted = set()
        mall_counted = set()
        toby_counted = set()
        deco_counted = set()
        hf_dry, osm_dry, rounds_used = False, bool(args.no_osm), 0
        otv_dry = bool(args.no_otv)
        ta_dry = bool(args.no_ta)
        op_dry = bool(getattr(args, 'no_op', False))
        mall_dry = bool(getattr(args, 'no_mall', False))
        toby_dry = bool(getattr(args, 'no_toby', False))
        deco_dry = bool(getattr(args, 'no_deco', False))

        def hf_screen(tag):
            """HotFrog 全量筛选(存量优先, counted 防同轮重复计数)"""
            added, stats, capped = screen_records(
                hotfrog_recs(), normalize, hf_done, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=hf_counted)
            log(f'[筛选-HotFrog·{tag}] 入库候选 {stats["added"]} | 重复 {stats["dup"]} '
                f'| 禁雷 {stats["mine"]} | 无效 {stats["bad"]} | 淘汰重入 {stats["reject"]}'
                + (' | 额度用尽, 剩余留待下轮' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   雷: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['HF'] = list(hf_done)[-200000:]   # 无效/淘汰的标记也要落盘(防中断重做)
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[入库] 备用池 {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def osm_screen(tag):
            added, stats, capped = screen_records(
                jsonl_recs(OSM_JSONL), normalize_osm, osm_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=osm_counted)
            log(f'[筛选-OSM·{tag}] 入库候选 {stats["added"]} | 重复 {stats["dup"]} '
                f'| 禁雷 {stats["mine"]} | 无效 {stats["bad"]} | 淘汰重入 {stats["reject"]}'
                + (' | 额度用尽, 剩余留待下轮' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   雷: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['OSM'] = list(osm_keys)[-100000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[入库] 备用池 {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def otv_screen(tag):
            added, stats, capped = screen_records(
                jsonl_recs(OTV_JSONL), normalize_otv, otv_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=otv_counted)
            log(f'[筛选-Overture·{tag}] 入库候选 {stats["added"]} | 重复 {stats["dup"]} '
                f'| 禁雷 {stats["mine"]} | 无效 {stats["bad"]} | 淘汰重入 {stats["reject"]}'
                + (' | 额度用尽, 剩余留待下轮' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   雷: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['OTV'] = list(otv_keys)[-500000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[入库] 备用池 {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def ta_screen(tag):
            added, stats, capped = screen_records(
                jsonl_recs(TA_JSONL), normalize_ta, ta_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=ta_counted)
            log(f'[筛选-TA·{tag}] 入库候选 {stats["added"]} | 重复 {stats["dup"]} '
                f'| 禁雷 {stats["mine"]} | 无效 {stats["bad"]} | 淘汰重入 {stats["reject"]}'
                + (' | 额度用尽, 剩余留待下轮' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   雷: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['TA'] = list(ta_keys)[-100000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[入库] 备用池 {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def kp_screen(tag):
            added, stats, capped = screen_records(
                jsonl_recs(KP_JSONL), normalize_kp, kp_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=kp_counted)
            log(f'[筛选-Kompass·{tag}] 入库候选 {stats["added"]} | 重复 {stats["dup"]} '
                f'| 禁雷 {stats["mine"]} | 无效 {stats["bad"]} | 淘汰重入 {stats["reject"]}'
                + (' | 额度用尽, 剩余留待下轮' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   雷: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['KP'] = list(kp_keys)[-200000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[入库] 备用池 {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def op_screen(tag):
            added, stats, capped = screen_records(
                jsonl_recs(OP_JSONL), normalize_op, op_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=op_counted)
            log(f'[筛选-Opendi·{tag}] 入库候选 {stats["added"]} | 重复 {stats["dup"]} '
                f'| 禁雷 {stats["mine"]} | 无效 {stats["bad"]} | 淘汰重入 {stats["reject"]}'
                + (' | 额度用尽, 剩余留待下轮' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   雷: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['OP'] = list(op_keys)[-200000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[入库] 备用池 {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def mall_screen(tag):
            added, stats, capped = screen_records(
                mall_recs(MALL_JSONL), normalize_mall, mall_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=mall_counted)
            log(f'[筛选-商场·{tag}] 入库候选 {stats["added"]} | 重复 {stats["dup"]} '
                f'| 禁雷 {stats["mine"]} | 无效 {stats["bad"]} | 淘汰重入 {stats["reject"]}'
                + (' | 额度用尽, 剩余留待下轮' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   雷: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['MALL'] = list(mall_keys)[-100000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[入库] 备用池 {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def toby_screen(tag):
            added, stats, capped = screen_records(
                toby_recs(TOBY_JSONL), normalize_toby, toby_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=toby_counted)
            log(f'[筛选-HelloToby·{tag}] 入库候选 {stats["added"]} | 重复 {stats["dup"]} '
                f'| 禁雷 {stats["mine"]} | 无效 {stats["bad"]} | 淘汰重入 {stats["reject"]}'
                + (' | 额度用尽, 剩余留待下轮' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   雷: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['TOBY'] = list(toby_keys)[-100000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[入库] 备用池 {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        def deco_screen(tag):
            added, stats, capped = screen_records(
                deco_recs(DECO_JSONL), normalize_deco, deco_keys, seen_ph, seen_nk,
                batch_ph, batch_nk, reject, quota - len(all_added), counted=deco_counted)
            log(f'[筛选-裝修佬·{tag}] 入库候选 {stats["added"]} | 重复 {stats["dup"]} '
                f'| 禁雷 {stats["mine"]} | 无效 {stats["bad"]} | 淘汰重入 {stats["reject"]}'
                + (' | 额度用尽, 剩余留待下轮' if capped else ''))
            for nm, why in stats['mine_samples']:
                log(f'   雷: {nm} <- {why}')
            if (added or stats['bad'] or stats['reject']) and not args.dry_run:
                st['DECO'] = list(deco_keys)[-100000:]
                save_ingest_state(st)
            if added and not args.dry_run:
                old, new = append_rows(added)
                log(f'[入库] 备用池 {old} -> {new} (+{len(added)})')
            all_added.extend(added)
            return added, stats, capped

        hf_dry = False    # HotFrog 上次成功采集但零新增(枯竭, 下轮重试会先刷新 sitemap)
        osm_dry = bool(args.no_osm)
        kp_dry = bool(getattr(args, 'no_kp', False))
        rounds_used = 0
        dry_retries = 0   # 连续「整轮零进展且全源枯竭」计数
        met = False
        rnd = 0

        while True:
            # ---- 终审检查点: 凑满 → 三轮审查 → 剔除后不足回炉补差额 ----
            if len(all_added) >= quota:
                if args.dry_run:
                    met = True
                    log(f'[演练] 候选 {len(all_added)} 条凑满, 跳过终审写回(不入库)')
                    break
                removed = multi_round_review(all_added, log)
                if removed:
                    n = prune_rows(removed, log)
                    reject |= removed
                    st['REJECT'] = list(reject)[-50000:]
                    save_ingest_state(st)
                    log(f'[终审] 剔除 {n} 条不合格记录并记入 REJECT(不再重试)')
                    all_added = [r for r in all_added if r['來源鏈接'] not in removed]
                else:
                    log('[终审] 三轮审查(R1禁雷/R2查重/R3质量)全部通过')
                if len(all_added) >= quota:
                    met = True
                    log(f'[循环] 终审后 {len(all_added)} 条 >= 目标, 达成收工')
                    break
                log(f'[循环] 终审后仅存 {len(all_added)}/{args.max_add} 条, 回炉补采差额')
            if args.max_rounds > 0 and rnd >= args.max_rounds:
                log(f'[循环] 到达 --max-rounds={args.max_rounds} 轮上限, 停止(断点不丢, 重跑续采)')
                break
            rnd += 1
            rounds_used = rnd
            log(f'===== 第 {rnd} 轮 采集→筛选清洗 =====')
            pre_round = len(all_added)
            # 源状态标志: 已 dry 的源本轮不会再有产出, 直接视为 stalled
            hf_stalled = False
            osm_stalled = bool(args.no_osm) or osm_dry
            otv_stalled = bool(args.no_otv) or otv_dry
            ta_stalled = bool(args.no_ta) or ta_dry
            kp_stalled = bool(getattr(args, 'no_kp', False)) or kp_dry
            op_stalled = bool(getattr(args, 'no_op', False)) or op_dry
            mall_stalled = bool(getattr(args, 'no_mall', False)) or mall_dry
            toby_stalled = bool(getattr(args, 'no_toby', False)) or toby_dry
            deco_stalled = bool(getattr(args, 'no_deco', False)) or deco_dry

            # ---- HotFrog: 筛存量(含上轮额度截断的遗留) → 采集 → 筛新采 ----
            if len(all_added) < quota and not hf_dry:
                hf_screen('存量')
            if len(all_added) < quota:
                cnt_before = jsonl_count(JSONL)
                hrc = run_harvest(args, first_round=(rnd == 1 or hf_dry))
                if hrc != 0:
                    hf_stalled = True
                    log(f'[HotFrog] 采集器退出码 {hrc}(被限流可启动 mihomo 后加 --proxy 重跑), 本轮跳过')
                elif jsonl_count(JSONL) == cnt_before and not hf_dry:
                    hf_dry = True
                    log('[HotFrog] 本批无新增记录(源枯竭)')
                elif jsonl_count(JSONL) == cnt_before:
                    hf_stalled = True
                    log('[HotFrog] 刷新后仍无新 URL(枯竭持续)')
                else:
                    hf_dry = False
                    hf_screen('新采')

            # ---- OSM: 筛存量 → 采集 → 筛新采 ----
            if len(all_added) < quota and not osm_dry:
                osm_screen('存量')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(OSM_JSONL)
                    orc = run_osm(args)
                    if orc != 0:
                        osm_stalled = True
                        log(f'[OSM] 采集器退出码 {orc}(Overpass 限流属常态), 本轮跳过')
                    elif jsonl_count(OSM_JSONL) == cnt_before:
                        osm_dry = True
                        osm_stalled = True
                        log('[OSM] 网格无新增记录, 本源已采尽')
                    else:
                        osm_screen('新采')

            # ---- Overture 开放数据集(release 月度快照, 同版本只采一次) ----
            if len(all_added) < quota and not otv_dry:
                otv_screen('存量')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(OTV_JSONL)
                    ovc = run_otv()
                    if ovc != 0:
                        otv_stalled = True
                        log(f'[Overture] 采集器退出码 {ovc}, 本轮跳过')
                    elif jsonl_count(OTV_JSONL) == cnt_before:
                        otv_dry = True
                        otv_stalled = True
                        log('[Overture] 本 release 已采过, 无新增')
                    else:
                        otv_screen('新采')

            # ---- TripAdvisor(页级断点, 每日续采增量) ----
            if len(all_added) < quota and not ta_dry:
                ta_screen('存量')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(TA_JSONL)
                    tac = run_ta()
                    if tac != 0:
                        ta_stalled = True
                        log(f'[TripAdvisor] 采集器退出码 {tac}(连续被拦可 --proxy), 本轮跳过')
                    elif jsonl_count(TA_JSONL) == cnt_before:
                        ta_dry = True
                        ta_stalled = True
                        log('[TripAdvisor] 无新增(已采尽或全被拦)')
                    else:
                        ta_screen('新采')

            # ---- Kompass B2B名录(DataDome/Edge, 队列断点, 每轮推进 kp-pages 页) ----
            if len(all_added) < quota and not kp_dry:
                kp_screen('存量')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(KP_JSONL)
                    kpc = run_kp(getattr(args, 'kp_pages', 120))
                    if kpc != 0:
                        kp_stalled = True
                        log(f'[Kompass] 采集器退出码 {kpc}(DataDome 过门失败/代理未起), 本轮跳过')
                    elif jsonl_count(KP_JSONL) == cnt_before:
                        kp_dry = True
                        kp_stalled = True
                        log('[Kompass] 队列无新增(已采尽或过门连续失败)')
                    else:
                        kp_screen('新采')

            # ---- Opendi B2B名录(直连, 队列断点, 每轮推进 op-pages 详情页) ----
            if len(all_added) < quota and not op_dry:
                op_screen('存量')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(OP_JSONL)
                    opc = run_op(getattr(args, 'op_pages', 400))
                    if opc != 0:
                        op_stalled = True
                        log(f'[Opendi] 采集器退出码 {opc}, 本轮跳过')
                    elif jsonl_count(OP_JSONL) == cnt_before:
                        op_dry = True
                        op_stalled = True
                        log('[Opendi] 队列无新增(已采尽)')
                    else:
                        op_screen('新采')

            # ---- 商场店铺目录(直连, 适配表式多商场, 断点 state_malls.json) ----
            if len(all_added) < quota and not mall_dry:
                mall_screen('存量')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(MALL_JSONL)
                    mlc = run_mall()
                    if mlc != 0:
                        mall_stalled = True
                        log(f'[商场] 采集器退出码 {mlc}, 本轮跳过')
                    elif jsonl_count(MALL_JSONL) == cnt_before:
                        mall_dry = True
                        mall_stalled = True
                        log('[商场] 目录无新增(适配表内商场已采尽, 加商场即扩量)')
                    else:
                        mall_screen('新采')

            # ---- HelloToby biz 商户(走代理, sitemap 断点 state_toby.json) ----
            if len(all_added) < quota and not toby_dry:
                toby_screen('存量')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(TOBY_JSONL)
                    tbc = run_toby(getattr(args, 'toby_pages', 120))
                    if tbc != 0:
                        toby_stalled = True
                        log(f'[HelloToby] 采集器退出码 {tbc}, 本轮跳过')
                    elif jsonl_count(TOBY_JSONL) == cnt_before:
                        toby_dry = True
                        toby_stalled = True
                        log('[HelloToby] sitemap 无新增(6360 页采尽, 源更新后自动续)')
                    else:
                        toby_screen('新采')

            # ---- 裝修佬公司库(探针模式, 电话栏 SSR 偶发, 空栏占位推进) ----
            if len(all_added) < quota and not deco_dry:
                deco_screen('存量')
                if len(all_added) < quota:
                    cnt_before = jsonl_count(DECO_JSONL)
                    dcc = run_deco(getattr(args, 'deco_pages', 25))
                    if dcc != 0:
                        deco_stalled = True
                        log(f'[裝修佬] 采集器退出码 {dcc}, 本轮跳过')
                    elif jsonl_count(DECO_JSONL) == cnt_before:
                        deco_dry = True
                        deco_stalled = True
                        log('[裝修佬] 详情页无新增(空栏占位期, 风控放开后自动续)')
                    else:
                        deco_screen('新采')

            # ---- Europages 探针(显式启用时, 用剩余额度) ----
            if getattr(args, 'with_ep', False) and len(all_added) < quota:
                epc = subprocess.call([sys.executable, os.path.join(BASE, 'harvest_europages.py')]
                                      + (['--proxy'] if args.proxy else []), cwd=BASE)
                if epc == 0:
                    added, stats, capped = screen_records(
                        jsonl_recs(EP_JSONL), normalize_ep, ep_keys, seen_ph, seen_nk,
                        batch_ph, batch_nk, reject, quota - len(all_added), counted=ep_counted)
                    log(f'[筛选-EP] 入库候选 {stats["added"]} | 重复 {stats["dup"]} '
                        f'| 禁雷 {stats["mine"]} | 无效 {stats["bad"]}')
                    if (added or stats['bad']) and not args.dry_run:
                        st['EP'] = list(ep_keys)[-100000:]
                        save_ingest_state(st)
                    if added and not args.dry_run:
                        old, new = append_rows(added)
                        log(f'[入库] 备用池 {old} -> {new} (+{len(added)})')
                    all_added.extend(added)
                else:
                    log(f'[Europages] 采集退出码 {epc}(被拦: 启动 mihomo 后 --proxy 可续断点)')

            got = len(all_added) - pre_round

            # ---- 停止/枯竭重试判定 ----
            if len(all_added) >= quota:
                continue   # 回顶部终审检查点
            if got == 0 and hf_stalled and osm_stalled and otv_stalled and ta_stalled and kp_stalled and op_stalled and mall_stalled and toby_stalled and deco_stalled:
                if args.max_add == 0:
                    log('[循环] 不限额模式: 全源采尽, 正常收工')
                    break
                dry_retries += 1
                if dry_retries >= args.dry_giveup:
                    log(f'[循环] 连续 {dry_retries} 轮全源零进展(枯竭重试到顶) → 任务失败')
                    rc = 2
                    break
                log(f'[循环] 全源枯竭重试 {dry_retries}/{args.dry_giveup}, '
                    f'等 {args.dry_wait}s 后继续(等 sitemap/源更新)')
                time.sleep(args.dry_wait)
            elif got == 0:
                log('[循环] 本轮颗粒无收(存量已筛尽且新采无增量), 下轮继续推进')
            else:
                dry_retries = 0

        total = len(all_added)
        if args.dry_run:
            verdict = ' — 演练模式结束(不入库)'
        elif args.max_add == 0:
            verdict = ' — 不限额模式结束(采尽/轮数上限)'
        elif met:
            verdict = ' — 已达目标(终审通过)'
        elif rc == 2:
            verdict = ' — 任务失败(全源枯竭凑不满, 断点不丢, 明日续采)'
        else:
            verdict = ' — 未达目标(轮数上限, 断点不丢, 重跑续采)'
        log(f'[汇总] 循环 {rounds_used} 轮, 本次共筛得 {total} 条{verdict}')

        # ---- 达标且条件符合 → 写入 D 盘数据库 ----
        if rc == 0 and not args.dry_run and not args.no_db:
            db_rc = subprocess.call([sys.executable, os.path.join(BASE, 'db_sync.py'), '--prune'],
                                    cwd=BASE)
            log(f'[数据库] D 盘 SQLite 同步{"完成" if db_rc == 0 else "失败(退出码 %d)" % db_rc}')
            if db_rc != 0 and rc == 0:
                rc = 0  # 库同步失败不影响 CSV 管道结果, 仅日志留痕
    except SystemExit:
        raise
    except Exception as e:
        import traceback
        log(f'[异常] {type(e).__name__}: {e}')
        traceback.print_exc()
        rc = 1
    finally:
        with open(log_path, 'a', encoding='utf-8') as f:
            f.write(f'===== {datetime.datetime.now().isoformat()} exit={rc} =====\n')
            f.write('\n'.join(lines) + '\n')
    sys.exit(rc)


if __name__ == '__main__':
    main()
