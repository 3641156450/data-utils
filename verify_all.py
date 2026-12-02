# -*- coding: utf-8 -*-
"""
xxxsourcexxxx（verify_all.py）

x audit_final.py xxxxxxx：xxxxxxxxxxsourcex，
xxxdataxxxxx「companyx + phone」xxxxxxxsourcexxxxx
company xxx，xx 100% xxxxxxxx。

xxxxxxxxxxxx，xxxxxxxxxxxxxxxcompanyx
xphone，xxxxxx：
  - xxxxxxx -> xxxxxx（dataxxxx，xxxxx）
  - xxxxxxxx -> xxxx（xxxxx）

xxxx（xxx yelo.rg xxx 5 xx）：
  1. HTML xxxxx（&amp; -> &）
  2. phonexxxx / xxxx / xxx / xxxx —— xxxxxxxx
  3. x company xxxx，companyxxphonexxxxxxxx
  4. companyxxxxxxx
  5. xxcompanyxxx

xx：requests, openpyxl
xx：
  python verify_all.py                      # xxxx + xx，xxxx
  python verify_all.py --limit 5            # xxx 5 x URL（xxxx）
  python verify_all.py --delay 0.2          # xxxxxxxx（xx 0.3）
  python verify_all.py --report xxxxxx.md
"""
import argparse
import html as H
import io
import os
import re
import sys
import time
import collections

import requests

try:
    import openpyxl
except ImportError:
    sys.exit("xx openpyxl：pip install openpyxl")

XLSX = "data/contacts_data.xlsx"
DEFAULT_REPORT = "xxxxxx.md"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36")
RETRY = 3
TIMEOUT = 20


def load_rows(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    out = []
    for r in list(wb["contacts"].iter_rows(values_only=True))[1:]:
        if any(c is not None and str(c).strip() != "" for c in r):
            out.append(tuple("" if c is None else str(c) for c in r[:6]))
    return out


def digits(s):
    """xxxxxx（phonexxxxxx）"""
    return re.sub(r"\D", "", s)


def split_cards(html_text):
    """x company xxxx，xxxxxxxx（xxxx、xx）"""
    return [b.lower() for b in re.split(r'<div class="company\b', html_text)[1:]]


def card_match(cards, name, tel, html_lower):
    """companyxxphonexxxxxxxxxxx；xxxxxx。"""
    d = digits(tel.replace("+852", ""))
    nl = name.lower()
    for blk in cards:
        if nl in blk and d and d in digits(blk):
            return True, "card"
#
    if nl in html_lower and d and d in digits(html_lower):
        return True, "page"
    return False, ""


def fetch(url, delay, session):
    for attempt in range(RETRY + 1):
        try:
            resp = session.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
            if resp.status_code == 200:
                return H.unescape(resp.text)
        except Exception:
            pass
        if attempt < RETRY:
            time.sleep(1.5 * (attempt + 1))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="xxx N xxx URL（xxx），0=xx")
    ap.add_argument("--delay", type=float, default=0.3, help="xxxxxxxx")
    ap.add_argument("--report", default=DEFAULT_REPORT, help="xxxxxx")
    args = ap.parse_args()

    rows = load_rows(XLSX)
    urls = list(dict.fromkeys(r[5] for r in rows))  # xxxx
    if args.limit:
        urls = urls[:args.limit]
    print(f"datax {len(rows)}，xxxsourcex {len(urls)}，xxxx…", flush=True)

    session = requests.Session()
    pages = {}   # url -> (cards, html_lower)
    failed = []
    for k, u in enumerate(urls, 1):
        h = fetch(u, args.delay, session)
        if h is None:
            failed.append(u)
        else:
            pages[u] = (split_cards(h), h.lower())
        if k % 50 == 0 or k == len(urls):
            print(f"  xx {k}/{len(urls)}，xx {len(failed)}", flush=True)
        time.sleep(args.delay)

#
    ok, wrong_page = [], []
    for i, r in enumerate(rows):
        name, tel, url = r[0], r[1], r[5]
        if url not in pages:
            wrong_page.append((i + 2, name, tel, url, "xxxxxx"))
            continue
        cards, hl = pages[url]
        m, how = card_match(cards, name, tel, hl)
        if m and how == "card":
            ok.append(i)
        else:
            wrong_page.append((i + 2, name, tel, url, how or "xxxxxxx"))

#
    unresolved = []
    moved = []
    for (rowno, name, tel, url, why) in wrong_page:
        d = digits(tel.replace("+852", ""))
        nl = name.lower()
        found = None
        for u, (cards, hl) in pages.items():
            m, _ = card_match(cards, name, tel, hl)
            if m:
                found = u
                break
        if found:
            moved.append((rowno, name, tel, url, found))
        else:
            unresolved.append((rowno, name, tel, url, why))

    lines = []
    lines.append("# xxxsourcexxxxxx\n")
    lines.append(f"- xxxx：{time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"- datax：{len(rows)}；xxxsourcex：{len(urls)}；xxxx：{len(pages)}；xxxx：{len(failed)}")
    lines.append(f"- xxxxxxxxxxx：**{len(ok)}/{len(rows)}**")
    lines.append(f"- xxxxxx、xxxxxsourcexxx（xxxx）：{len(moved)}")
    lines.append(f"- xxxsourcexxxxx（xxx）：{len(unresolved)}")
    lines.append("")
    if failed:
        lines.append("## xxxxx URL\n")
        for u in failed:
            lines.append(f"- {u}")
        lines.append("")
    if moved:
        lines.append("## xxxx（companyx+phonexxxxsourcexxx，dataxxxx）\n")
        for x in moved[:50]:
            lines.append(f"- x{x[0]} {x[1]} | {x[2]} | xx{x[3]} -> xx{x[4]}")
        lines.append("")
    if unresolved:
        lines.append("## xxxxxxx（xxxxx）\n")
        for x in unresolved[:100]:
            lines.append(f"- x{x[0]} {x[1]} | {x[2]} | {x[3]} | {x[4]}")
        lines.append("")

    verdict = "PASS" if not unresolved and not failed else "REVIEW"
    lines.append(f"## xxxx：**{verdict}**\n")
    if verdict == "PASS":
        lines.append("xxdataxxxxsourcex（xxx）xxxx，xxx 100% xxxx。")
    else:
        lines.append("xxxxxxx，xxx；xxxxxxxxxxx，xxxdataxx。")

    text = "\n".join(lines)
    with io.open(args.report, "w", encoding="utf-8") as f:
        f.write(text)
    print("\n" + text[:3000])
    print(f"\nxxxxx：{args.report}")


if __name__ == "__main__":
    main()
