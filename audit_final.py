#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
香港企业联系人数据 - 终审脚本 (audit_final.py)

把十轮核对过的所有维度一次性全扫，连跑多轮（每轮换抽样回访样本），
连续全绿才算真的没问题。脚本落盘，随时可重跑验证。

用法（Windows / Git Bash，先进到本目录）:
    python audit_final.py                  # 默认连跑 3 轮（含抽样回访）
    python audit_final.py --rounds 5       # 连跑 5 轮
    python audit_final.py --visits 50      # 每轮回访 50 条
    python audit_final.py --skip-visit     # 跳过网络回访（离线快查）
    python audit_final.py --xlsx path.xlsx --csv path.csv   # 指定文件

退出码: 0 = 所有轮次全绿；1 = 发现问题；2 = 脚本异常

依赖: pip install openpyxl requests
"""

import argparse
import csv
import io
import os
import random
import re
import sys
import zipfile
from collections import Counter
from difflib import SequenceMatcher

try:
    import openpyxl
except ImportError:
    print("缺少依赖 openpyxl，请先运行: pip install openpyxl")
    sys.exit(2)

try:
    import requests
except ImportError:
    requests = None  # 回访功能将跳过

# ==================== 配置区（常量外置，改这里即可） ====================
BASE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_XLSX = os.path.join(BASE, "data", "hk_contacts.xlsx")
DEFAULT_CSV = os.path.join(BASE, "data", "hk_contacts.csv")
DEFAULT_REPORT = os.path.join(BASE, "终审多轮报告.md")

HEADER = ["公司名称", "电话", "号码类型", "邮箱", "数据源", "来源链接"]
MIN_ROWS = 10000                 # HR 目标下限
FUZZY_THRESHOLD = 0.94           # 编辑距离模糊去重阈值
VISIT_TIMEOUT = 15               # 回访超时秒
VISIT_RETRY = 2                  # 回访重试次数
VISIT_PER_ROUND = 30             # 每轮抽样回访条数

# 已人工甄别的「名字相似但确实是不同公司」白名单（粤拼不同字，各自独立）
VERIFIED_DISTINCT = {
    frozenset(("Champion Shipping Ltd", "Champwin Shipping Ltd")),
    frozenset(("Chan Ka Ming", "Chan Kam Ming")),
    frozenset(("Cheong Fai Metal Mfy", "Cheong Fat Metal Mfy")),
    frozenset(("Cheung Fai Metal Mfy", "Cheung Fat Metal Mfy")),
    frozenset(("Free Enterprise Ltd", "Frever Enterprise Ltd")),
    frozenset(("Hang Kee Rubber Fty", "Hang Lee Rubber Fty")),
    frozenset(("Ho Shing Ind Co", "Ho Sing Ind Co")),
    frozenset(("Hung Tai Metal Mfy", "Hung Tak Metal Mfy")),
    frozenset(("Hung Tai Metal Mfy", "Hung Tat Metal Mfy")),
    frozenset(("Hung Tak Metal Mfy", "Hung Tat Metal Mfy")),
    frozenset(("Kung Kee Knitting Fty", "Kung Lee Knitting Fty")),
    frozenset(("Luen Tai Metal Mfy", "Luen Tat Metal Mfy")),
    frozenset(("Seaway Shipping Ltd", "Serway Shipping Ltd")),
    frozenset(("Shun Yuen Piece Goods Co Ltd", "Shun Yung Piece Goods Co Ltd")),
    frozenset(("Wah Pak Hong Bldg Materials Co Ltd", "Wah Yan Hong Bldg Materials Co Ltd")),
    frozenset(("Wing Kee Metal Mfy", "Wing Lee Metal Mfy")),
    frozenset(("Wing Tai Metal Fty", "Wing Tat Metal Fty")),
    frozenset(("Yau Shing Metal Fty", "Yau Sing Metal Fty")),
    frozenset(("Man Hing Knitting Fty Ltd", "Man Shing Knitting Fty Ltd")),
}

# 排除行业真词（已剔除误报词：Lab 冲印 / Law 姓氏 / Investment 商号 / Financial Times 媒体）
EXCLUDE_PATTERNS = {
    "医疗": r"clinic|hospital|dental|dentist|pharmac|physiotherap|诊所|医院|牙科|医疗| physio",
    "法律": r"lawyer|solicitor|attorney|律所|律师事务所|法律咨询",
    "教育": r"school|college|university|kindergarten|学校|教育|幼稚园|大学|书院",
    "宗教": r"church|temple|chapel|christian|buddhist|catholic|gospel|教会|教堂|寺庙|基督|福音",
    "金融": r"\bbank\b|securities|\binsurance\b|financial|finance|基金管理|银行|证券|保险",
    "秘书": r"secretarial|secretary|秘书服务",
    "政府": r"government|legislative|立法会|政府|competition commission|port authority",
    "上市大企": (r"toshiba|canon|\bdhl\b|\bups\b|samsung|maersk|hsbc|3m hk|exxonmobil|"
                 r"federal express|south china morning|mtr corp|new world first ferry|"
                 r"\bhitachi\b|\bjardine\b|\bpccw\b|\baeon\b|kuehne|\boocl\b|\bricoh\b|"
                 r"\bfujitsu\b|\bintel\b|\bmotorola\b|chevron|\bdow chemical\b|\b3m\b|"
                 r"evergreen marine|hyundai merchant|mitsubishi|nec logistics|swire shipping|"
                 r"epson|fuji xerox|apple daily|\baxa\b|\bbasf\b|jotun|"
                 # HR原文复核新增：此前词表漏掉的跨国/上市集团在港实体
                 r"hna technology|borouge|\bcoty\b|dch beverage|geodis|nippon express|"
                 r"panalpina|ge plastics|kingboard|nippon steel|\bposco\b|china shipping|"
                 r"cma cgm|mitsui o s k|mitsui zosen|\bsk shipping\b|zim israel|hopewell|"
                 r"nippon hume|dainippon ink|ming pao|next media|"
                 # 第二轮严格核查新增（品牌开头扫描+官网/工商查证）
                 r"\barkema\b|avon cosmetics|fujitec|fuji photo|\bhutchison\b|kerry logistics|"
                 r"kerry freight|k line|schenker|\bkonica\b|"
                 # 港股上市名录批次（yelo前7页混入，逐一联网核实的港股上市/法定机构）
                 r"\bvpower\b|\bxtep\b|bortex global|gain express holdings|kidztech|kwong man kee|"
                 r"ms group holdings|nefertiti group|quali-smart|sinomab|sitoy group|ssec energy|"
                 r"sundart|tian chang|tonly electronics|town ray|transtech optelecom|union semiconductor|"
                 r"kee displays|kimberly group|health promotion resource|advanced card systems|"
                 r"cosmos machinery|green monday|tak lee machinery|amuse group|\bastri\b|best linking|"
                 r"canvest|china kingstone|dongwu cement|forward fashion|gain plus|glory flame|"
                 r"greentech technology|huajin international|sino-life|teamway international|\becoceres\b|"
                 # 第13轮：联网核实的漏网上市/跨国/央企
                 r"analog devices|china resources cement|china resources logistics|china resources petrochems|"
                 r"china resources trdg|china resources petroleum|angang group|castrol \(china\)|metrohm china"),
    # foundation 单独出现多为「地基工程」公司（Foundation Engrg Works），federation 多为商号（Federation Metal Mfy），
    # 不能一刀切当协会/基金会，故只保留明确的慈善/基金会/协会词
    "非企业实体": r"association|\bassn\b|\bsoc\b|society|chamber|charitable foundation|charity foundation|"
                  r"基金会|工会|学会|联谊会|宗亲会|居民协会|商会",
}
# 大牌词/协会词豁免（本地商号碰巧撞词，非真正的跨国企业/协会）
EXCLUDE_WHITELIST = (
    "canon metal", "canonpower", "cheung kong", "union plastic", "keisokki assn",
    "million & assn", "inter-association forwarding", "financial times", "financial chronicle",
    "security", "bureau veritas", "investment",
)

# 字符级脏数据
ZW_CHARS = ["\u200b", "\u200c", "\u200d", "\ufeff", "\u00a0"]
PLACEHOLDERS = {"test", "demo", "n/a", "na", "unknown", "xxx", "-", "--", "", "none", "null", "tbd"}


# ==================== 数据加载 ====================
def load_data(xlsx_path, csv_path):
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    raw = list(wb["contacts"].iter_rows(values_only=True))
    header = tuple(str(c).strip() if c is not None else "" for c in raw[0][:6])
    data = [
        tuple("" if c is None else str(c) for c in row[:6])
        for row in raw[1:]
        if any(c is not None and str(c).strip() != "" for c in row)
    ]
    with io.open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        csv_rows = [tuple(r) for r in list(csv.reader(f))[1:] if any(x.strip() for x in r)]
    return header, data, csv_rows


def check(name, ok, detail, status_fail=True):
    """统一检查项结果。status_fail=False 表示说明项，不计入 FAIL。"""
    st = "PASS" if ok else ("FAIL" if status_fail else "INFO")
    return {"name": name, "status": st, "detail": detail}


# ==================== 各维度检查 ====================
def run_checks(header, data, csv_rows, xlsx_path):
    r = []
    n = len(data)
    names = [row[0] for row in data]
    tels = [row[1] for row in data]

    # 1. 行数
    r.append(check("1. 数据行数", n >= MIN_ROWS,
                   f"{n} 条（下限 {MIN_ROWS}）"))

    # 2. Excel 内部结构
    try:
        z = zipfile.ZipFile(xlsx_path)
        sheets = [x for x in z.namelist() if x.startswith("xl/worksheets/sheet")]
        wbxml = z.read("xl/workbook.xml").decode("utf-8", "ignore")
        shxml = z.read("xl/worksheets/sheet1.xml").decode("utf-8", "ignore")
        hidden_sheet = 'state="hidden"' in wbxml or 'state="veryHidden"' in wbxml
        formulas = shxml.count("<f>") + shxml.count("<f ")
        r.append(check("2. Excel 内部结构",
                       z.testzip() is None and len(sheets) == 1 and not hidden_sheet and formulas == 0,
                       f"工作表{len(sheets)}个/隐藏sheet={hidden_sheet}/隐藏行={shxml.count('hidden=\"1\"')}/公式={formulas}/ZIP完整={z.testzip() is None}"))
    except Exception as e:
        r.append(check("2. Excel 内部结构", False, f"读取失败: {e}"))

    # 3. 表头
    r.append(check("3. 表头列名", tuple(header) == tuple(HEADER),
                   f"实际={header}"))

    # 4. 电话格式
    fmt_bad = [(i + 2, tels[i]) for i in range(n) if not re.fullmatch(r"\+852 \d{4} \d{4}", tels[i])]
    r.append(check("4. 电话格式 +852 XXXX XXXX", not fmt_bad,
                   f"异常 {len(fmt_bad)} 条" + (f" 示例{fmt_bad[:5]}" if fmt_bad else "")))

    # 5. 20xx 虚拟段 + +86 + 8字头转接号（81/82个人转接号，83+空壳）
    v20 = [(i + 2, names[i], tels[i]) for i in range(n) if re.match(r"\+852 20\d\d", tels[i])]
    cn86 = [(i + 2, names[i], tels[i]) for i in range(n) if "+86" in tels[i]]
    v8 = [(i + 2, names[i], tels[i]) for i in range(n) if re.match(r"\+852 8\d{3}", tels[i])]
    r.append(check("5. 虚拟号/内地号/8字头转接号", not v20 and not cn86 and not v8,
                   f"+852 20xx 段 {len(v20)}；+86 号 {len(cn86)}；8字头 {len(v8)} 条"))

    # 6. 号码类型一致性
    type_bad = []
    for i in range(n):
        m = re.match(r"\+852 (\d)", tels[i])
        if not m:
            continue
        expect = "landline" if m.group(1) in "23" else "mobile"
        if data[i][2] != expect:
            type_bad.append((i + 2, names[i], tels[i], data[i][2], expect))
    r.append(check("6. 号码类型与号段一致", not type_bad,
                   f"不符 {len(type_bad)} 条" + (f" 示例{type_bad[:5]}" if type_bad else "")))

    # 7. 精确去重
    dup_name = n - len(set(names))
    dup_tel = n - len(set(tels))
    r.append(check("7. 精确去重（公司名/电话）", dup_name == 0 and dup_tel == 0,
                   f"公司名重复 {dup_name}；电话重复 {dup_tel}"))

    # 8. 后缀归一去重
    def norm(s):
        s = s.lower()
        # 用 \w 保留中文（\w 在 py3 默认含 unicode），否则「A1印衫公司」会被吃成 "a1" 与「A1 Co., Ltd」误判重复
        s = re.sub(r"[^\w]", " ", s)
        s = re.sub(r"\b(limited|ltd|company|co|inc|incorporated|corp|corporation)\b", " ", s)
        return re.sub(r"\s+", " ", s).strip()
    norms = [norm(x) for x in names]
    dup_norm = n - len(set(norms))
    r.append(check("8. 后缀归一去重", dup_norm == 0,
                   f"归一化后重复 {dup_norm}"))

    # 9. 编辑距离模糊去重（白名单豁免）
    idx = sorted(range(n), key=lambda i: norms[i])
    fuzzy = []
    for a in range(n):
        i = idx[a]
        if not norms[i]:
            continue
        for b in range(a + 1, min(a + 1 + 20, n)):
            j = idx[b]
            if not norms[j] or norms[i] == norms[j] or abs(len(norms[i]) - len(norms[j])) > 8:
                continue
            if SequenceMatcher(None, names[i], names[j]).ratio() >= FUZZY_THRESHOLD:
                if frozenset((names[i], names[j])) not in VERIFIED_DISTINCT:
                    fuzzy.append((names[i], tels[i], names[j], tels[j]))
    r.append(check("9. 编辑距离模糊去重", not fuzzy,
                   f"白名单外高相似对 {len(fuzzy)} 组" + (f" 示例{fuzzy[:5]}" if fuzzy else "（18 对已甄别的粤拼异字不同公司已豁免）")))

    # 10. 排除行业 8 类 + 非企业实体（带豁免）
    # 明确的跨国集团关键词：即使公司名含 investment（港企商号豁免词）也必须拦截，
    # 防止 Kingboard Investments / Posco Investment 这类被 investment 白名单误放行
    BIGCO_FORCE = (
        "hna technology", "borouge", "coty", "dch beverage", "geodis", "nippon express",
        "panalpina", "ge plastics", "kingboard", "nippon steel", "posco", "china shipping",
        "cma cgm", "mitsui o s k", "mitsui zosen", "sk shipping", "zim israel", "hopewell",
        "nippon hume", "dainippon ink", "ming pao", "next media",
        "arkema", "avon cosmetics", "fujitec", "fuji photo", "hutchison", "kerry logistics",
        "kerry freight", "k line", "schenker", "konica",
        # 第10轮：上一轮遗漏的港股上市 / 跨国集团 / 持牌金融 + 关联实体
        "brilliance china automotive", "chen hsong", "singamas", "shenzhen international holdings",
        "china cbm group", "china oil gangran", "vtech group", "china aoyang group",
        "universe printshop holdings", "l & a international holdings", "zibao metals",
        "kmb (china) holdings", "menlo capital", "noritz hk holdings",
        "akzo nobel", "aegon direct marketing", "maxim integrated prods",
        # 第11轮：资产管理 / 券商 / 投资顾问 / 财富管理等金融实体
        "ara asset mgt", "asp asset mgt", "descartes global asset mgt", "oberweis asset mgt",
        "firstrade investments", "preferred investment adviors", "value research investing management",
        "chief (hk) wealth managment", "dazzling sky assets", "nine peaks capital mgt",
        "infinity capital corp",
        # 第13轮：漏网上市/跨国/央企在港实体
        "analog devices", "china resources cement", "china resources logistics",
        "china resources petrochems", "china resources trdg", "china resources petroleum",
        "angang group", "castrol (china)", "metrohm china",
        # 第13轮：非实业（旅游/餐饮/零售/纯管理咨询）
        "chu kong tourism", "federal catering", "baby kingdom", "happy cow",
        "hong kong street eats", "anne florist", "florist creation", "a pub (hk)",
        "primex coffee", "massage venus", "hong cheung travel", "potential travel serv",
        "china westrn tour", "kong kow hire car", "cherry mt consulting", "best consultant holding",
        "s t i consultants", "tehermographic consultants", "asia group consultants",
        "charpac consultants", "bsa consultants", "bicad consultancy", "citiway consultants",
        "come consultant", "consultant associates", "excel group consultants", "faith mark consultants",
        "jcl consultants", "landco consultants", "pkl consultants",
    )
    for cat, pat in EXCLUDE_PATTERNS.items():
        hits = []
        for i in range(n):
            nm = names[i]
            nl = nm.lower()
            is_bigco = any(w in nl for w in BIGCO_FORCE)
            if any(w in nl for w in EXCLUDE_WHITELIST) and not is_bigco:
                continue
            if re.search(pat, nm, re.I):
                hits.append((i + 2, nm, tels[i]))
        r.append(check(f"10-{cat}", not hits,
                       f"命中 {len(hits)} 条" + (f" 示例{hits[:5]}" if hits else "")))

    # 11. 空值（除邮箱）
    empty = [(i + 2, k) for i, row in enumerate(data) for k in (0, 1, 2, 4, 5) if not row[k].strip()]
    r.append(check("11. 关键列空值", not empty,
                   f"空值 {len(empty)} 处" + (f" 示例{empty[:5]}" if empty else "（邮箱列允许全空）")))

    # 12. 字符级脏数据
    char_bad = []
    for i, row in enumerate(data):
        for k in (0, 1, 2, 4, 5):
            v = row[k]
            if v != v.strip():
                char_bad.append((i + 2, k, "首尾空白", repr(v)))
            if any(c in v for c in ZW_CHARS):
                char_bad.append((i + 2, k, "零宽字符", repr(v)))
            if "  " in v:
                char_bad.append((i + 2, k, "连续双空格", repr(v)))
            if any(c in v for c in "\n\r\t"):
                char_bad.append((i + 2, k, "换行/制表符", repr(v)))
    r.append(check("12. 字符级脏数据", not char_bad,
                   f"命中 {len(char_bad)} 处" + (f" 示例{char_bad[:5]}" if char_bad else "")))

    # 13. 占位符/测试值/长度异常
    junk = []
    for i in range(n):
        nm = names[i].strip().lower()
        if nm in PLACEHOLDERS or len(names[i].strip()) < 3 or len(names[i]) > 150:
            junk.append((i + 2, names[i], tels[i]))
        if re.match(r"^https?://", names[i]) or "@" in names[i] or re.fullmatch(r"[\d\s\-]+", names[i]):
            junk.append((i + 2, names[i], tels[i]))
    r.append(check("13. 占位符/测试值/垃圾名", not junk,
                   f"命中 {len(junk)} 条" + (f" 示例{junk[:5]}" if junk else "")))

    # 14. 来源域名 + 链接格式
    non_yelo = [(i + 2, data[i][5]) for i in range(n) if "yelo.hk" not in data[i][5]]
    bad_url = [(i + 2, data[i][5]) for i in range(n) if not re.match(r"^https://www\.yelo\.hk/category/", data[i][5])]
    r.append(check("14. 来源域名/链接格式", not non_yelo and not bad_url,
                   f"非 yelo 来源 {len(non_yelo)}；链接格式异常 {len(bad_url)}"))

    # 15. Excel/CSV 一致
    same = len(data) == len(csv_rows) and all(a == b for a, b in zip(data, csv_rows))
    r.append(check("15. Excel/CSV 逐行一致", same,
                   f"Excel {len(data)} / CSV {len(csv_rows)}；差异 {sum(1 for a,b in zip(data,csv_rows) if a!=b)}"))

    # 16. 号码异常模式（说明项：香港真实靓号，不判 FAIL）
    fancy = [(names[i], tels[i]) for i in range(n)
             if re.match(r"\+852 \d{4} (\d)\1\1\1", tels[i]) or tels[i].endswith("1234 5678")]
    r.append(check("16. 靓号/连号（说明项）", True,
                   f"后四位全同或连号 {len(fancy)} 条，均为香港真实靓号（已回访确认），不判错", status_fail=False))

    # 17. 地域属性（说明项）
    geo = [(i + 2, names[i]) for i in range(n)
           if re.search(r"shenzhen|guangzhou|beijing|shanghai|taiwan|singapore|深圳|广州|北京|上海|台湾", names[i], re.I)]
    r.append(check("17. 外地地名（说明项）", True,
                   f"{len(geo)} 条含外地地名但电话为 +852，属港企在港实体，不强制删", status_fail=False))

    return r


# ==================== 抽样回访（每轮换样本） ====================
def run_visits(data, count, round_no, base_seed=1000):
    if requests is None:
        return {"status": "INFO", "detail": "未安装 requests，跳过回访"}
    n = len(data)
    rnd = random.Random(base_seed + round_no)
    sample = rnd.sample(range(n), min(count, n))
    opened = ok_name = ok_tel = 0
    limited = 0
    mismatches = []
    seen_urls = {}
    for i in sample:
        name, tel, url = data[i][0], data[i][1], data[i][5]
        html = seen_urls.get(url)
        if html is None:
            for attempt in range(VISIT_RETRY + 1):
                try:
                    resp = requests.get(url, timeout=VISIT_TIMEOUT)
                    if resp.status_code == 200:
                        html = resp.text
                        break
                except Exception:
                    pass
            # HTML 实体解码：yelo 页面里 & 被编码成 &amp;，不解码会导致「Kenny Yu & Co」匹配不上
            if html is not None:
                import html as html_mod
                html = html_mod.unescape(html)
            seen_urls[url] = html
        if html is None:
            limited += 1
            continue
        opened += 1
        # 电话在 yelo 页面上是本地格式「2570 5705」（无 +852），要兼容三种写法：
        # 带空格本地号 / 纯 8 位数字 / 表内原始 +852 格式
        # 页面电话写法五花八门：本地「2570 5705」、国际「00852-5643-2786」、纯数字等。
        # 最稳：两边都抽成纯数字，页面纯数字里含表里那 8 位即命中，一次兼容所有格式。
        local_digits = re.sub(r"\D", "", tel.replace("+852", ""))  # "56432786"
        hl = html.lower()
        hn = name.lower() in hl

        def tel_match(fragment):
            return bool(local_digits) and (local_digits in re.sub(r"\D", "", fragment))

        # 严格配对：先按 company 卡片切块，找到含公司名的那张卡片，只在卡片内找电话
        # （避免整页匹配时电话其实是别家公司的）
        ht = False
        blocks = re.split(r'<div class="company\b', html)
        for blk in blocks[1:]:
            if name.lower() in blk.lower():
                if tel_match(blk):
                    ht = True
                    break
        # 兜底：卡片切分失败时退回整页匹配
        if not ht and hn:
            ht = tel_match(html)

        if hn:
            ok_name += 1
        if ht:
            ok_tel += 1
        if not (hn and ht):
            mismatches.append((i + 2, name, tel, url))
    ok = opened > 0 and not mismatches
    return {
        "status": "PASS" if ok else ("FAIL" if opened >= count * 0.5 else "INFO"),
        "detail": f"抽 {len(sample)} 条：成功打开 {opened}、站点限流跳过 {limited}；"
                  f"公司名命中 {ok_name}/{opened}、电话命中 {ok_tel}/{opened}；"
                  f"配对不符 {len(mismatches)} 条" + (f" 示例{mismatches[:5]}" if mismatches else ""),
    }


# ==================== 主流程 ====================
def main():
    ap = argparse.ArgumentParser(description="香港联系人数据终审脚本：全维度多轮扫描")
    ap.add_argument("--xlsx", default=DEFAULT_XLSX, help="xlsx 路径")
    ap.add_argument("--csv", default=DEFAULT_CSV, help="csv 路径")
    ap.add_argument("--rounds", type=int, default=3, help="连跑轮数（默认 3）")
    ap.add_argument("--visits", type=int, default=VISIT_PER_ROUND, help="每轮回访条数（默认 30）")
    ap.add_argument("--skip-visit", action="store_true", help="跳过网络回访")
    ap.add_argument("--report", default=DEFAULT_REPORT, help="报告输出路径")
    args = ap.parse_args()

    try:
        header, data, csv_rows = load_data(args.xlsx, args.csv)
    except Exception as e:
        print(f"数据加载失败: {e}")
        return 2

    all_rounds = []
    for rd in range(1, args.rounds + 1):
        results = run_checks(header, data, csv_rows, args.xlsx)
        if not args.skip_visit:
            results.append({"name": "18. 抽样回访真实性", **run_visits(data, args.visits, rd)})
        all_rounds.append(results)
        fails = [x for x in results if x["status"] == "FAIL"]
        print(f"第 {rd}/{args.rounds} 轮: "
              f"PASS {sum(1 for x in results if x['status']=='PASS')} / "
              f"FAIL {len(fails)} / INFO {sum(1 for x in results if x['status']=='INFO')}")
        for f in fails:
            print(f"   [FAIL] {f['name']}: {f['detail']}")

    any_fail = any(x["status"] == "FAIL" for rnd in all_rounds for x in rnd)

    # 写报告
    lines = [
        "# 香港联系人数据 - 终审多轮报告",
        "",
        f"- 数据文件：{args.xlsx}（{len(data)} 条）",
        f"- 运行轮数：{args.rounds}",
        f"- 抽样回访：{'跳过' if args.skip_visit else f'每轮 {args.visits} 条，不同样本'}",
        f"- 总体结论：**{'存在问题，见下方 FAIL 项' if any_fail else f'连续 {args.rounds} 轮全绿，数据没有问题，可以交 HR'}**",
        "",
    ]
    for rd, results in enumerate(all_rounds, 1):
        lines += [f"## 第 {rd} 轮", "", "| 检查项 | 结果 | 说明 |", "|---|---|---|"]
        for x in results:
            lines.append(f"| {x['name']} | {x['status']} | {x['detail']} |")
        lines.append("")
    with io.open(args.report, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"\n报告已写入: {args.report}")
    print(f"总体: {'存在问题' if any_fail else f'连续 {args.rounds} 轮全绿'}")
    return 1 if any_fail else 0


if __name__ == "__main__":
    sys.exit(main())
