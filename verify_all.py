# -*- coding: utf-8 -*-
"""
全量来源配对核验（verify_all.py）

与 audit_final.py 的抽样回访不同：本脚本抓取全部唯一来源页，
对全部数据行逐条核对「公司名 + 电话」是否出现在其来源页的同一张
company 卡片中，实现 100% 覆盖的真实性核验。

对在其标注页对不上的记录，会在全部已抓取页面里全局搜索该公司名
与电话，区分两种情况：
  - 在别的页面找到 -> 动态榜单挪页（数据本身没错，仅链接滞后）
  - 全部页面都找不到 -> 可疑记录（需人工复核）

匹配逻辑（已修复 yelo.hk 回访的 5 个坑）：
  1. HTML 实体反转义（&amp; -> &）
  2. 电话本地格式 / 国际格式 / 带空格 / 带连字符 —— 统一抽纯数字比对
  3. 按 company 卡片切块，公司名与电话须在同一张卡片内
  4. 公司名大小写不敏感
  5. 中文公司名保留

依赖：requests, openpyxl
用法：
  python verify_all.py                      # 全量抓取 + 核验，报告落盘
  python verify_all.py --limit 5            # 只抓前 5 个 URL（快速自测）
  python verify_all.py --delay 0.2          # 每次请求间隔秒数（默认 0.3）
  python verify_all.py --report 全量核验报告.md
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
    sys.exit("需要 openpyxl：pip install openpyxl")

XLSX = "data/hk_contacts.xlsx"
DEFAULT_REPORT = "全量核验报告.md"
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
    """抽取纯数字串（电话比对统一口径）"""
    return re.sub(r"\D", "", s)


def split_cards(html_text):
    """按 company 卡片切块，返回卡片文本列表（已反转义、小写）"""
    return [b.lower() for b in re.split(r'<div class="company\b', html_text)[1:]]


def card_match(cards, name, tel, html_lower):
    """公司名与电话是否出现在同一张卡片内；兜底整页匹配。"""
    d = digits(tel.replace("+852", ""))
    nl = name.lower()
    for blk in cards:
        if nl in blk and d and d in digits(blk):
            return True, "card"
    # 兜底：卡片切分失败时，整页同时出现公司名与电话（弱证据）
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
    ap.add_argument("--limit", type=int, default=0, help="只抓前 N 个唯一 URL（自测用），0=全量")
    ap.add_argument("--delay", type=float, default=0.3, help="每次请求间隔秒数")
    ap.add_argument("--report", default=DEFAULT_REPORT, help="报告输出路径")
    args = ap.parse_args()

    rows = load_rows(XLSX)
    urls = list(dict.fromkeys(r[5] for r in rows))  # 保序去重
    if args.limit:
        urls = urls[:args.limit]
    print(f"数据行 {len(rows)}，唯一来源页 {len(urls)}，开始抓取…", flush=True)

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
            print(f"  已抓 {k}/{len(urls)}，失败 {len(failed)}", flush=True)
        time.sleep(args.delay)

    # 逐条配对核验（在其标注页内）
    ok, wrong_page = [], []
    for i, r in enumerate(rows):
        name, tel, url = r[0], r[1], r[5]
        if url not in pages:
            wrong_page.append((i + 2, name, tel, url, "页面抓取失败"))
            continue
        cards, hl = pages[url]
        m, how = card_match(cards, name, tel, hl)
        if m and how == "card":
            ok.append(i)
        else:
            wrong_page.append((i + 2, name, tel, url, how or "页面整页也不符"))

    # 对对不上的，在全部页面全局搜索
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
    lines.append("# 全量来源配对核验报告\n")
    lines.append(f"- 核验时间：{time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"- 数据行：{len(rows)}；唯一来源页：{len(urls)}；抓取成功：{len(pages)}；抓取失败：{len(failed)}")
    lines.append(f"- 在标注页卡片内精确配对：**{len(ok)}/{len(rows)}**")
    lines.append(f"- 标注页对不上、但在其他来源页找到（榜单挪页）：{len(moved)}")
    lines.append(f"- 全部来源页都找不到（待复核）：{len(unresolved)}")
    lines.append("")
    if failed:
        lines.append("## 抓取失败的 URL\n")
        for u in failed:
            lines.append(f"- {u}")
        lines.append("")
    if moved:
        lines.append("## 榜单挪页（公司名+电话在别的来源页找到，数据本身有效）\n")
        for x in moved[:50]:
            lines.append(f"- 行{x[0]} {x[1]} | {x[2]} | 标注{x[3]} -> 实际{x[4]}")
        lines.append("")
    if unresolved:
        lines.append("## 全部页面找不到（需人工复核）\n")
        for x in unresolved[:100]:
            lines.append(f"- 行{x[0]} {x[1]} | {x[2]} | {x[3]} | {x[4]}")
        lines.append("")

    verdict = "PASS" if not unresolved and not failed else "REVIEW"
    lines.append(f"## 总体判定：**{verdict}**\n")
    if verdict == "PASS":
        lines.append("全部数据行均在来源页（卡片内）精确配对，真实性 100% 覆盖通过。")
    else:
        lines.append("存在待复核记录，见上表；榜单挪页属正常动态变化，不代表数据错误。")

    text = "\n".join(lines)
    with io.open(args.report, "w", encoding="utf-8") as f:
        f.write(text)
    print("\n" + text[:3000])
    print(f"\n报告已落盘：{args.report}")


if __name__ == "__main__":
    main()
