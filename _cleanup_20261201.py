# -*- coding: utf-8 -*-
"""工作目录清理 2026-12-01 —— 用户确认: 纯垃圾+明确备份+灰色地带, 命脉死保.
删除走 Windows 回收站(SHFileOperationW, FOF_ALLOWUNDO), 可恢复.
用法: python -X utf8 _cleanup_20261201.py [--apply]  不带 --apply 仅 dry-run.
"""
import ctypes
import os
import sys
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APPLY = '--apply' in sys.argv

# ---------- 死保清单(绝不删) ----------
KEEP_EXPLICIT = {
    # 正式数据 / 抑制表
    'data/hk_contacts_backup.csv',
    'data/hk_contacts_deliver_60000.csv',
    'data/hk_contacts_main10000.csv',
    'data/delivered_history.txt',
    # 断点底账
    'state_deco.json', 'state_kompass.json', 'state_malls.json', 'state_toby.json',
    'data/state_europages.json', 'data/state_ingest.json', 'data/state_opendi.json',
    'data/state_osm.json', 'data/state_overture.json', 'data/state_tripadvisor.json',
    'kompass_sm_activity.txt', 'data/hotfrog_urls_1.txt', 'data/hotfrog_urls_2.txt',
    # 采集记录底账
    'data/hotfrog_records.jsonl', 'data/kompass_records.jsonl', 'data/mall_records.jsonl',
    'data/opendi_records.jsonl', 'data/osm_records.jsonl', 'data/toby_records.jsonl',
    'data/tripadvisor_records.jsonl', 'data/overture_records.jsonl', 'data/overture_hk.parquet',
    # 审计凭证(剔除清单/盲审)
    'data/pool_removed_delivered_20261201.csv', 'data/pool_removed_industry_20261201.csv',
    'data/deliver_removed_20261126.csv', 'data/repair_junk_removed_20261126.csv',
    'data/blind_audit_20261126.json',
    # 规则文档 / 配置
    'HR初筛对照表.md', 'README.md', 'config.yaml', 'config.demo.yaml',
    'config.trial.yaml', 'requirements.txt', 'run.bat',
}
# 所有 .py 脚本死保 —— ban_rules 的 AST 从历史排雷脚本收集, 一个都不能丢
KEEP_SUFFIX = ('.py',)

# ---------- 删除清单 ----------
# A. 纯垃圾: 缓存 / 探测页 / 图片 / 临时脚本
TRASH_A = [
    '__pycache__',
    'cp_block.html', 'kp_block.html', 'eaa_result.html', 'eaa_captcha.png', 'sample_input.html',
    'kompass_edge.html', 'kompass_headed.html', 'kompass_hk.html', 'kompass_hk2.html',
    'kompass_hk_main.html', 'kompass_hkhome.html', 'kompass_list.html', 'kompass_s11.html',
    'kompass_view.png', 'kompass_view2.png', 'kompass_cookies.json',
    'kompass_sm_activity-localization.txt', 'kompass_sm_localization.txt',
    'probe2.html', 'probe3.html', 'probe6.html', 'probe7.html', 'probe_ck.txt',
    'probe_d1.html', 'probe_deco2.html', 'probe_deco_company.html', 'probe_deco_detail.html',
    'probe_deco_p.html', 'probe_decoman.html', 'probe_dt.html', 'probe_dt2.html',
    'probe_mega.html', 'probe_new.html', 'probe_ntp_api.json', 'probe_toby.html',
    'probe_toby_biz.html', 'probe_toby_client.js', 'probe_toby_ds.html', 'probe_toby_pro.html',
    'probe_toby_sitemap-merchant.xml', 'probe_toby_sitemap.xml', 'probe_toby_sm2.xml',
    'probe_toby_store.xml',
    'list_junk.py.tmp',  # 占位, list_junk.py 本身是 .py 死保, 不删
    'data/_altcha_page.html', 'data/_altcha_widget.js', 'data/_cp_dine.html',
    'data/_cp_shop.html', 'data/_epc.html', 'data/_hc_dine.html', 'data/_hc_probe.html',
    'data/_twp.html', 'data/_omniscan.txt', 'data/_r1_eyeball.txt', 'data/_r2_eyeball.txt',
    'data/_round2_eyeball.txt', 'data/_audit_final.txt',
    'data/hk_contacts_backup', 'data/clean_increment_test.csv',
    'data/overlap_report_20261201.csv', 'data/europages_records.jsonl',
    'data/discarded_yp_banned_source.jsonl',
]
TRASH_A_GLOB = ['data/probe_*.json']

# B. 明确备份: .bak/.stage/旧库目录/preclean与clean副本
TRASH_B = [
    'data/backup_before_clear_20261124',
    'state_toby.json.bak_20261129', 'state_toby.json.stage_20261129',
    'data/state_ingest.json.bak_20261129', 'data/toby_records.jsonl.bak_20261129',
    'data/final_nongov_10000.backup.json',
    'data/hk_contacts_backup_preclean_20261201.csv',
    'data/hk_contacts_backup_clean_20261201.csv',
    'data/hk_contacts_backup.xlsx', 'data/hk_contacts_main10000.xlsx',
    'data/hk_contacts_pure.csv', 'data/hk_contacts_pure.xlsx',
]

# C. 灰色地带: 早期中间数据 / 目录 / 历史报告 md
TRASH_C = [
    'data/final_10000.json', 'data/final_nongov.json', 'data/final_pure_assoc.json',
    'data/clean_assoc_base.json', 'data/clean_assoc_only.json', 'data/pure_assoc_base.json',
    'data/new_sources_v3.json', 'data/new_sources_v3_uniq.json', 'data/discovered_sources.json',
    'data/exhibitions_records.json', 'data/jewelry_ids.json', 'data/jewelry_records.json',
    'data/new_assoc_records.json', 'data/assoc_all.json', 'data/assoc_details.json',
    'data/assoc_expand.json', 'data/assoc_harvest.json', 'data/assoc_hkiaia.json',
    'data/assoc_hkkp_hkmma.json', 'data/assoc_hkmma.json', 'data/assoc_hkoptical.json',
    'data/assoc_member_pages.json', 'data/assoc_pwsdal.json', 'data/assoc_raw.json',
    'data/wikidata_hk_raw.json', 'data/extracted.jsonl', 'data/gov_datasets_raw.json',
    'data/gov_records.json', 'data/hkkp.html',
    'data/assoc', 'data/assoc_discover', 'data/assoc_pages', 'data/gov_samples',
    'data/new_sources', 'data/raw',
    'hk_contacts',
]
TRASH_C_GLOB = ['*.md']

# ---------- 构建清单 ----------
raw = []
for label, items in (('A纯垃圾', TRASH_A), ('B明确备份', TRASH_B), ('C灰色地带', TRASH_C)):
    for it in items:
        if it:
            raw.append((label, it))
for label, pats in (('A纯垃圾', TRASH_A_GLOB), ('C灰色地带', TRASH_C_GLOB)):
    for pat in pats:
        for p in sorted(ROOT.glob(pat)):
            raw.append((label, p.relative_to(ROOT).as_posix()))

delete, keep_blocked = [], []
seen = set()
for label, rel in raw:
    p = ROOT / rel
    key = str(p)
    if key in seen:
        continue
    seen.add(key)
    if not p.exists():
        continue
    relposix = p.relative_to(ROOT).as_posix() if p != ROOT else ''
    # 死保判断
    blocked = (relposix in KEEP_EXPLICIT or p.suffix in KEEP_SUFFIX or p.name.startswith('.'))
    if blocked:
        keep_blocked.append((label, relposix))
        continue
    delete.append((label, rel))


def dsize(p):
    if p.is_dir():
        return sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
    return p.stat().st_size


total = sum(dsize(ROOT / rel) for _, rel in delete)
print('=' * 64)
print('清理清单 (用户确认: 纯垃圾+明确备份+灰色地带; 命脉死保)')
print('=' * 64)
for label in ('A纯垃圾', 'B明确备份', 'C灰色地带'):
    group = [(l, r) for l, r in delete if l == label]
    print(f'\n--- {label}: {len(group)} 项, {dsize(ROOT/group[0][1]) if False else sum(dsize(ROOT/r) for _, r in group)/1024/1024:.1f} MB ---')
    for _, r in group:
        print('  ', r)
print(f'\n死保拦截(未删): {len(keep_blocked)} 项')
for label, r in keep_blocked[:20]:
    print(f'   [{label}] {r}')
print(f'\n合计删除 {len(delete)} 项 / {total/1024/1024:.1f} MB')

# ---------- 执行: 走回收站 ----------
if APPLY:
    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [
            ('hwnd', wintypes.HWND), ('wFunc', wintypes.UINT),
            ('pFrom', wintypes.LPCWSTR), ('pTo', wintypes.LPCWSTR),
            ('fFlags', ctypes.c_uint16), ('fAnyOperationsAborted', wintypes.BOOL),
            ('hNameMappings', ctypes.c_void_p), ('lpszProgressTitle', wintypes.LPCWSTR),
        ]
    FO_DELETE = 3
    FOF_ALLOWUNDO = 0x40
    FOF_NOCONFIRMATION = 0x10
    FOF_SILENT = 0x4
    FOF_NOERRORUI = 0x400
    ok = fail = 0
    # 分批(每批<=40项), 避免命令行超长
    for i in range(0, len(delete), 40):
        batch = [str(ROOT / r) for _, r in delete[i:i + 40]]
        op = SHFILEOPSTRUCTW()
        op.hwnd = None
        op.wFunc = FO_DELETE
        op.pFrom = '\0'.join(batch) + '\0'
        op.pTo = None
        op.fFlags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
        res = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
        for path in batch:
            if not os.path.exists(path):
                ok += 1
            else:
                fail += 1
                print('  [未删]', path)
        print(f'  批次 {i//40+1}: SHFileOperation={res}, 已移走 {ok-len(batch)+sum(1 for p in batch if not os.path.exists(p))}/{len(batch)}')
    print(f'\n完成: 成功 {ok}/{len(delete)}, 失败 {fail}')
else:
    print('\n[DRY-RUN] 未删除。确认无误后加 --apply 执行(走回收站, 可恢复)。')
