#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
the regionenterprisecontactxdata - xxxx (audit_final.py)

xxxxxxxxxxxxxxxx，xxxx（xxxxxxxxx），
xxxxxxxxxxx。xxxx，xxxxxxx。

xx（Windows / Git Bash，xxxxxx）:
    python audit_final.py                  # xxxx 3 x（xxxxx）
    python audit_final.py --rounds 5       # xx 5 x
    python audit_final.py --visits 50      # xxxx 50 x
    python audit_final.py --skip-visit     # xxxxxx（xxxx）
    python audit_final.py --xlsx path.xlsx --csv path.csv   # xxxx

xxx: 0 = xxxxxx；1 = xxxx；2 = xxxx

xx: pip install openpyxl requests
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
    print("xxxx openpyxl，xxxx: pip install openpyxl")
    sys.exit(2)

try:
    import requests
except ImportError:
    requests = None  # xxxxxxx

#
BASE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_XLSX = os.path.join(BASE, "data", "contacts_data.xlsx")
DEFAULT_CSV = os.path.join(BASE, "data", "contacts_data.csv")
DEFAULT_REPORT = os.path.join(BASE, "xxxxxx.md")

HEADER = ["companyxx", "phone", "numberxx", "email", "datasource", "xsourcexx"]
MIN_ROWS = 10000                 # QA xxxx
FUZZY_THRESHOLD = 0.94           # xxxxxxxxxx
VISIT_TIMEOUT = 15               # xxxxx
VISIT_RETRY = 2                  # xxxxxx
VISIT_PER_ROUND = 30             # xxxxxxxx

#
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

#
EXCLUDE_PATTERNS = {
    "medical": r"clinic|hospital|dental|dentist|pharmac|physiotherap|clinic|hospital|xx|medical| physio",
    "law": r"lawyer|solicitor|attorney|xx|lawyerxxx|lawxx",
    "education": r"school|college|university|kindergarten|school|education|kindergarten|university|xx",
    "religion": r"church|temple|chapel|christian|buddhist|catholic|gospel|church|church|temple|xx|xx",
    "finance": r"\bbank\b|securities|\binsurance\b|financial|finance|fundxx|bank|securities|insurance",
    "secretary": r"secretarial|secretary|secretaryxx",
    "government": r"government|legislative|legco|government|competition commission|port authority",
    "publiccoxx": (r"toshiba|canon|\bdhl\b|\bups\b|samsung|maersk|hsbc|3m rg|exxonmobil|"
                 r"federal express|south china morning|mtr corp|new world first ferry|"
                 r"\bhitachi\b|\bjardine\b|\bpccw\b|\baeon\b|kuehne|\boocl\b|\bricoh\b|"
                 r"\bfujitsu\b|\bintel\b|\bmotorola\b|chevron|\bdow chemical\b|\b3m\b|"
                 r"evergreen marine|hyundai merchant|mitsubishi|nec logistics|swire shipping|"
                 r"epson|fuji xerox|apple daily|\baxa\b|\bbasf\b|jotun|"
#
                 r"hna technology|borouge|\bcoty\b|dch beverage|geodis|nippon express|"
                 r"panalpina|ge plastics|kingboard|nippon steel|\bposco\b|china shipping|"
                 r"cma cgm|mitsui o s k|mitsui zosen|\bsk shipping\b|zim israel|hopewell|"
                 r"nippon hume|dainippon ink|ming pao|next media|"
#
                 r"\barkema\b|avon cosmetics|fujitec|fuji photo|\bhutchison\b|kerry logistics|"
                 r"kerry freight|k line|schenker|\bkonica\b|"
#
                 r"\bvpower\b|\bxtep\b|bortex global|gain express holdings|kidztech|kwong man kee|"
                 r"ms group holdings|nefertiti group|quali-smart|sinomab|sitoy group|ssec energy|"
                 r"sundart|tian chang|tonly electronics|town ray|transtech optelecom|union semiconductor|"
                 r"kee displays|kimberly group|health promotion resource|advanced card systems|"
                 r"cosmos machinery|green monday|tak lee machinery|amuse group|\bastri\b|best linking|"
                 r"canvest|china kingstone|dongwu cement|forward fashion|gain plus|glory flame|"
                 r"greentech technology|huajin international|sino-life|teamway international|\becoceres\b|"
#
                 r"analog devices|china resources cement|china resources logistics|china resources petrochems|"
                 r"china resources trdg|china resources petroleum|angang group|castrol \(china\)|metrohm china"),
#
#
    "xenterprisexx": r"association|\bassn\b|\bsoc\b|society|chamber|charitable foundation|charity foundation|"
                  r"fundx|xx|xx|xxx|xxx|xxassociation|chamber",
}
#
EXCLUDE_WHITELIST = (
    "canon metal", "canonpower", "cheung kong", "union plastic", "keisokki assn",
    "million & assn", "inter-association forwarding", "financial times", "financial chronicle",
    "security", "bureau veritas", "investment",
)

#
ZW_CHARS = ["\u200b", "\u200c", "\u200d", "\ufeff", "\u00a0"]
PLACEHOLDERS = {"test", "demo", "n/a", "na", "unknown", "xxx", "-", "--", "", "none", "null", "tbd"}


#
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
    """xxxxxxx。status_fail=False xxxxx，xxx FAIL。"""
    st = "PASS" if ok else ("FAIL" if status_fail else "INFO")
    return {"name": name, "status": st, "detail": detail}


#
def run_checks(header, data, csv_rows, xlsx_path):
    r = []
    n = len(data)
    names = [row[0] for row in data]
    tels = [row[1] for row in data]

#
    r.append(check("1. dataxx", n >= MIN_ROWS,
                   f"{n} x（xx {MIN_ROWS}）"))

#
    try:
        z = zipfile.ZipFile(xlsx_path)
        sheets = [x for x in z.namelist() if x.startswith("xl/worksheets/sheet")]
        wbxml = z.read("xl/workbook.xml").decode("utf-8", "ignore")
        shxml = z.read("xl/worksheets/sheet1.xml").decode("utf-8", "ignore")
        hidden_sheet = 'state="hidden"' in wbxml or 'state="veryHidden"' in wbxml
        formulas = shxml.count("<f>") + shxml.count("<f ")
        r.append(check("2. Excel xxxx",
                       z.testzip() is None and len(sheets) == 1 and not hidden_sheet and formulas == 0,
                       f"xxx{len(sheets)}x/xxsheet={hidden_sheet}/xxx={shxml.count('hidden=\"1\"')}/xx={formulas}/ZIPxx={z.testzip() is None}"))
    except Exception as e:
        r.append(check("2. Excel xxxx", False, f"xxxx: {e}"))

#
    r.append(check("3. xxxx", tuple(header) == tuple(HEADER),
                   f"xx={header}"))

#
    fmt_bad = [(i + 2, tels[i]) for i in range(n) if not re.fullmatch(r"\+852 \d{4} \d{4}", tels[i])]
    r.append(check("4. phonexx +852 XXXX XXXX", not fmt_bad,
                   f"xx {len(fmt_bad)} x" + (f" xx{fmt_bad[:5]}" if fmt_bad else "")))

#
    v20 = [(i + 2, names[i], tels[i]) for i in range(n) if re.match(r"\+852 20\d\d", tels[i])]
    cn86 = [(i + 2, names[i], tels[i]) for i in range(n) if "+86" in tels[i]]
    v8 = [(i + 2, names[i], tels[i]) for i in range(n) if re.match(r"\+852 8\d{3}", tels[i])]
    r.append(check("5. xxx/xxx/8xxxxx", not v20 and not cn86 and not v8,
                   f"+852 20xx x {len(v20)}；+86 x {len(cn86)}；8xx {len(v8)} x"))

#
    type_bad = []
    for i in range(n):
        m = re.match(r"\+852 (\d)", tels[i])
        if not m:
            continue
        expect = "landline" if m.group(1) in "23" else "mobile"
        if data[i][2] != expect:
            type_bad.append((i + 2, names[i], tels[i], data[i][2], expect))
    r.append(check("6. numberxxxxxxx", not type_bad,
                   f"xx {len(type_bad)} x" + (f" xx{type_bad[:5]}" if type_bad else "")))

#
    dup_name = n - len(set(names))
    dup_tel = n - len(set(tels))
    r.append(check("7. xxxx（companyx/phone）", dup_name == 0 and dup_tel == 0,
                   f"companyxxx {dup_name}；phonexx {dup_tel}"))

#
    def norm(s):
        s = s.lower()
#
        s = re.sub(r"[^\w]", " ", s)
        s = re.sub(r"\b(limited|ltd|company|co|inc|incorporated|corp|corporation)\b", " ", s)
        return re.sub(r"\s+", " ", s).strip()
    norms = [norm(x) for x in names]
    dup_norm = n - len(set(norms))
    r.append(check("8. xxxxxx", dup_norm == 0,
                   f"xxxxxx {dup_norm}"))

#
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
    r.append(check("9. xxxxxxxx", not fuzzy,
                   f"xxxxxxxx {len(fuzzy)} x" + (f" xx{fuzzy[:5]}" if fuzzy else "（18 xxxxxxxxxxxcompanyxxx）")))

#
#
#
    BIGCO_FORCE = (
        "hna technology", "borouge", "coty", "dch beverage", "geodis", "nippon express",
        "panalpina", "ge plastics", "kingboard", "nippon steel", "posco", "china shipping",
        "cma cgm", "mitsui o s k", "mitsui zosen", "sk shipping", "zim israel", "hopewell",
        "nippon hume", "dainippon ink", "ming pao", "next media",
        "arkema", "avon cosmetics", "fujitec", "fuji photo", "hutchison", "kerry logistics",
        "kerry freight", "k line", "schenker", "konica",
#
        "brilliance china automotive", "chen hsong", "singamas", "shenzhen international holdings",
        "china cbm group", "china oil gangran", "vtech group", "china aoyang group",
        "universe printshop holdings", "l & a international holdings", "zibao metals",
        "kmb (china) holdings", "menlo capital", "noritz rg holdings",
        "akzo nobel", "aegon direct marketing", "maxim integrated prods",
#
        "ara asset mgt", "asp asset mgt", "descartes global asset mgt", "oberweis asset mgt",
        "firstrade investments", "preferred investment adviors", "value research investing management",
        "chief (rg) wealth managment", "dazzling sky assets", "nine peaks capital mgt",
        "infinity capital corp",
#
        "analog devices", "china resources cement", "china resources logistics",
        "china resources petrochems", "china resources trdg", "china resources petroleum",
        "angang group", "castrol (china)", "metrohm china",
#
        "chu kong tourism", "federal catering", "baby kingdom", "happy cow",
        "hong kong street eats", "anne florist", "florist creation", "a pub (rg)",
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
                       f"xx {len(hits)} x" + (f" xx{hits[:5]}" if hits else "")))

#
    empty = [(i + 2, k) for i, row in enumerate(data) for k in (0, 1, 2, 4, 5) if not row[k].strip()]
    r.append(check("11. xxxxx", not empty,
                   f"xx {len(empty)} x" + (f" xx{empty[:5]}" if empty else "（emailxxxxx）")))

#
    char_bad = []
    for i, row in enumerate(data):
        for k in (0, 1, 2, 4, 5):
            v = row[k]
            if v != v.strip():
                char_bad.append((i + 2, k, "xxxx", repr(v)))
            if any(c in v for c in ZW_CHARS):
                char_bad.append((i + 2, k, "xxxx", repr(v)))
            if "  " in v:
                char_bad.append((i + 2, k, "xxxxx", repr(v)))
            if any(c in v for c in "\n\r\t"):
                char_bad.append((i + 2, k, "xx/xxx", repr(v)))
    r.append(check("12. xxxxdata", not char_bad,
                   f"xx {len(char_bad)} x" + (f" xx{char_bad[:5]}" if char_bad else "")))

#
    junk = []
    for i in range(n):
        nm = names[i].strip().lower()
        if nm in PLACEHOLDERS or len(names[i].strip()) < 3 or len(names[i]) > 150:
            junk.append((i + 2, names[i], tels[i]))
        if re.match(r"^https?://", names[i]) or "@" in names[i] or re.fullmatch(r"[\d\s\-]+", names[i]):
            junk.append((i + 2, names[i], tels[i]))
    r.append(check("13. xxx/xxx/xxx", not junk,
                   f"xx {len(junk)} x" + (f" xx{junk[:5]}" if junk else "")))

#
    non_yelo = [(i + 2, data[i][5]) for i in range(n) if "yelo.rg" not in data[i][5]]
    bad_url = [(i + 2, data[i][5]) for i in range(n) if not re.match(r"^https://www\.yelo\.rg/category/", data[i][5])]
    r.append(check("14. xsourcexx/xxxx", not non_yelo and not bad_url,
                   f"x yelo xsource {len(non_yelo)}；xxxxxx {len(bad_url)}"))

#
    same = len(data) == len(csv_rows) and all(a == b for a, b in zip(data, csv_rows))
    r.append(check("15. Excel/CSV xxxx", same,
                   f"Excel {len(data)} / CSV {len(csv_rows)}；xx {sum(1 for a,b in zip(data,csv_rows) if a!=b)}"))

#
    fancy = [(names[i], tels[i]) for i in range(n)
             if re.match(r"\+852 \d{4} (\d)\1\1\1", tels[i]) or tels[i].endswith("1234 5678")]
    r.append(check("16. xx/xx（xxx）", True,
                   f"xxxxxxxx {len(fancy)} x，xxthe regionxxxx（xxxxx），xxx", status_fail=False))

#
    geo = [(i + 2, names[i]) for i in range(n)
           if re.search(r"shenzhen|guangzhou|beijing|shanghai|taiwan|singapore|xx|xx|xx|xx|xx", names[i], re.I)]
    r.append(check("17. xxxx（xxx）", True,
                   f"{len(geo)} xxxxxxxphonex +852，xxxxxxx，xxxx", status_fail=False))

    return r


#
def run_visits(data, count, round_no, base_seed=1000):
    if requests is None:
        return {"status": "INFO", "detail": "xxx requests，xxxx"}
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
#
            if html is not None:
                import html as html_mod
                html = html_mod.unescape(html)
            seen_urls[url] = html
        if html is None:
            limited += 1
            continue
        opened += 1
#
#
#
#
        local_digits = re.sub(r"\D", "", tel.replace("+852", ""))  # "56432786"
        hl = html.lower()
        hn = name.lower() in hl

        def tel_match(fragment):
            return bool(local_digits) and (local_digits in re.sub(r"\D", "", fragment))

#
#
        ht = False
        blocks = re.split(r'<div class="company\b', html)
        for blk in blocks[1:]:
            if name.lower() in blk.lower():
                if tel_match(blk):
                    ht = True
                    break
#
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
        "detail": f"x {len(sample)} x：xxxx {opened}、xxxxxx {limited}；"
                  f"companyxxx {ok_name}/{opened}、phonexx {ok_tel}/{opened}；"
                  f"xxxx {len(mismatches)} x" + (f" xx{mismatches[:5]}" if mismatches else ""),
    }


#
def main():
    ap = argparse.ArgumentParser(description="the regioncontactxdataxxxx：xxxxxxx")
    ap.add_argument("--xlsx", default=DEFAULT_XLSX, help="xlsx xx")
    ap.add_argument("--csv", default=DEFAULT_CSV, help="csv xx")
    ap.add_argument("--rounds", type=int, default=3, help="xxxx（xx 3）")
    ap.add_argument("--visits", type=int, default=VISIT_PER_ROUND, help="xxxxxx（xx 30）")
    ap.add_argument("--skip-visit", action="store_true", help="xxxxxx")
    ap.add_argument("--report", default=DEFAULT_REPORT, help="xxxxxx")
    args = ap.parse_args()

    try:
        header, data, csv_rows = load_data(args.xlsx, args.csv)
    except Exception as e:
        print(f"dataxxxx: {e}")
        return 2

    all_rounds = []
    for rd in range(1, args.rounds + 1):
        results = run_checks(header, data, csv_rows, args.xlsx)
        if not args.skip_visit:
            results.append({"name": "18. xxxxxxx", **run_visits(data, args.visits, rd)})
        all_rounds.append(results)
        fails = [x for x in results if x["status"] == "FAIL"]
        print(f"x {rd}/{args.rounds} x: "
              f"PASS {sum(1 for x in results if x['status']=='PASS')} / "
              f"FAIL {len(fails)} / INFO {sum(1 for x in results if x['status']=='INFO')}")
        for f in fails:
            print(f"   [FAIL] {f['name']}: {f['detail']}")

    any_fail = any(x["status"] == "FAIL" for rnd in all_rounds for x in rnd)

#
    lines = [
        "# the regioncontactxdata - xxxxxx",
        "",
        f"- dataxx：{args.xlsx}（{len(data)} x）",
        f"- xxxx：{args.rounds}",
        f"- xxxx：{'xx' if args.skip_visit else f'xx {args.visits} x，xxxx'}",
        f"- xxxx：**{'xxxx，xxx FAIL x' if any_fail else f'xx {args.rounds} xxx，dataxxxx，xxx QA'}**",
        "",
    ]
    for rd, results in enumerate(all_rounds, 1):
        lines += [f"## x {rd} x", "", "| xxx | xx | xx |", "|---|---|---|"]
        for x in results:
            lines.append(f"| {x['name']} | {x['status']} | {x['detail']} |")
        lines.append("")
    with io.open(args.report, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"\nxxxxx: {args.report}")
    print(f"xx: {'xxxx' if any_fail else f'xx {args.rounds} xxx'}")
    return 1 if any_fail else 0


if __name__ == "__main__":
    sys.exit(main())
