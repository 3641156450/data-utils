# -*- coding: utf-8 -*-
"""xxxxxx 2026-12-01 —— xxxx: xxx+xxxx+xxxx, xxxx.
xxx Windows xxx(SHFileOperationW, FOF_ALLOWUNDO), xxx.
xx: python -X utf8 _cleanup_20261201.py [--apply]  xx --apply x dry-run.
"""
import ctypes
import os
import sys
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APPLY = '--apply' in sys.argv

# ---------- xxxx(xxx) ----------
KEEP_EXPLICIT = {
#
    'data/rg_contacts_backup.csv',
    'data/rg_contacts_deliver_60000.csv',
    'data/rg_contacts_main10000.csv',
    'data/delivered_history.txt',
#
    'state_deco.json', 'state_siteB.json', 'state_malls.json', 'state_siteD.json',
    'data/state_europages.json', 'data/state_ingest.json', 'data/state_siteE.json',
    'data/state_osm.json', 'data/state_siteC.json', 'data/state_siteF.json',
    'siteB_sm_activity.txt', 'data/siteA_urls_1.txt', 'data/siteA_urls_2.txt',
#
    'data/siteA_records.jsonl', 'data/siteB_records.jsonl', 'data/mall_records.jsonl',
    'data/siteE_records.jsonl', 'data/osm_records.jsonl', 'data/siteD_records.jsonl',
    'data/siteF_records.jsonl', 'data/siteC_records.jsonl', 'data/siteC_hk.parquet',
#
    'data/pool_removed_delivered_20261201.csv', 'data/pool_removed_industry_20261201.csv',
    'data/deliver_removed_20261126.csv', 'data/repair_junk_removed_20261126.csv',
    'data/blind_audit_20261126.json',
#
    'HRxfilterxxx.md', 'README.md', 'config.yaml', 'config.demo.yaml',
    'config.trial.yaml', 'requirements.txt', 'run.bat',
}
# xx .py xxxx —— ban_rules x AST xxxxxxxxx, xxxxxx
KEEP_SUFFIX = ('.py',)

# ---------- xxxx ----------
#
TRASH_A = [
    '__pycache__',
    'cp_block.html', 'kp_block.html', 'eaa_result.html', 'eaa_captcha.png', 'sample_input.html',
    'siteB_edge.html', 'siteB_headed.html', 'siteB_hk.html', 'siteB_hk2.html',
    'siteB_hk_main.html', 'siteB_hkhome.html', 'siteB_list.html', 'siteB_s11.html',
    'siteB_view.png', 'siteB_view2.png', 'siteB_cookies.json',
    'siteB_sm_activity-localization.txt', 'siteB_sm_localization.txt',
    'probe2.html', 'probe3.html', 'probe6.html', 'probe7.html', 'probe_ck.txt',
    'probe_d1.html', 'probe_deco2.html', 'probe_deco_company.html', 'probe_deco_detail.html',
    'probe_deco_p.html', 'probe_decoman.html', 'probe_dt.html', 'probe_dt2.html',
    'probe_mega.html', 'probe_new.html', 'probe_ntp_api.json', 'probe_siteD.html',
    'probe_siteD_biz.html', 'probe_siteD_client.js', 'probe_siteD_ds.html', 'probe_siteD_pro.html',
    'probe_siteD_sitemap-merchant.xml', 'probe_siteD_sitemap.xml', 'probe_siteD_sm2.xml',
    'probe_siteD_store.xml',
    'list_junk.py.tmp',  # xx, list_junk.py xxx .py xx, xx
    'data/_altcha_page.html', 'data/_altcha_widget.js', 'data/_cp_dine.html',
    'data/_cp_shop.html', 'data/_epc.html', 'data/_hc_dine.html', 'data/_hc_probe.html',
    'data/_twp.html', 'data/_omniscan.txt', 'data/_r1_eyeball.txt', 'data/_r2_eyeball.txt',
    'data/_round2_eyeball.txt', 'data/_audit_final.txt',
    'data/rg_contacts_backup', 'data/clean_increment_test.csv',
    'data/overlap_report_20261201.csv', 'data/europages_records.jsonl',
    'data/discarded_yp_banned_source.jsonl',
]
TRASH_A_GLOB = ['data/probe_*.json']

#
TRASH_B = [
    'data/backup_before_clear_20261124',
    'state_siteD.json.bak_20261129', 'state_siteD.json.stage_20261129',
    'data/state_ingest.json.bak_20261129', 'data/siteD_records.jsonl.bak_20261129',
    'data/final_nongov_10000.backup.json',
    'data/rg_contacts_backup_preclean_20261201.csv',
    'data/rg_contacts_backup_clean_20261201.csv',
    'data/rg_contacts_backup.xlsx', 'data/rg_contacts_main10000.xlsx',
    'data/rg_contacts_pure.csv', 'data/rg_contacts_pure.xlsx',
]

#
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
    'contacts_data',
]
TRASH_C_GLOB = ['*.md']

# ---------- xxxx ----------
raw = []
for label, items in (('Axxx', TRASH_A), ('Bxxxx', TRASH_B), ('Cxxxx', TRASH_C)):
    for it in items:
        if it:
            raw.append((label, it))
for label, pats in (('Axxx', TRASH_A_GLOB), ('Cxxxx', TRASH_C_GLOB)):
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
#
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
print('xxxx (xxxx: xxx+xxxx+xxxx; xxxx)')
print('=' * 64)
for label in ('Axxx', 'Bxxxx', 'Cxxxx'):
    group = [(l, r) for l, r in delete if l == label]
    print(f'\n--- {label}: {len(group)} x, {dsize(ROOT/group[0][1]) if False else sum(dsize(ROOT/r) for _, r in group)/1024/1024:.1f} MB ---')
    for _, r in group:
        print('  ', r)
print(f'\nxxxx(xx): {len(keep_blocked)} x')
for label, r in keep_blocked[:20]:
    print(f'   [{label}] {r}')
print(f'\nxxxx {len(delete)} x / {total/1024/1024:.1f} MB')

# ---------- xx: xxxx ----------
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
#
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
                print('  [xx]', path)
        print(f'  xx {i//40+1}: SHFileOperation={res}, xxx {ok-len(batch)+sum(1 for p in batch if not os.path.exists(p))}/{len(batch)}')
    print(f'\nxx: xx {ok}/{len(delete)}, xx {fail}')
else:
    print('\n[DRY-RUN] xxx。xxxxxx --apply xx(xxxx, xxx)。')
