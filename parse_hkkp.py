#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解析 hkkp 塑胶联合会静态名录：Company:...Tel:852-xxxx 结构。验证单站产能。"""
import re, html, sys
sys.stdout.reconfigure(encoding="utf-8")

t=open('data/hkkp.html',encoding='utf-8',errors='ignore').read()
tt=re.sub(r'<[^>]+>',' ',html.unescape(t))
tt=re.sub(r'[ \t\xa0]+',' ',tt)
# 按 "Company:" 切块
blocks=re.split(r'\bCompany\s*:',tt)[1:]
print('公司块数:',len(blocks))

NAME=re.compile(r'^\s*(.{3,120}?)\s+Rep\.?\s*:',re.I)
TEL=re.compile(r'Tel\s*:\s*852[-\s]?([\d\s,\-]{8,20})')
TEL2=re.compile(r'(?<!\d)([2-9]\d{3})[-\s]?(\d{4})(?!\d)')

records=[]
for b in blocks:
    nm=NAME.search(b)
    name=nm.group(1).strip() if nm else ''
    tm=TEL.search(b)
    tels=[]
    if tm:
        seg=tm.group(1)
        for a,bb in TEL2.findall(seg): tels.append(a+bb)
    if not tels:
        # 退而求其次：块内前200字找固话
        for a,bb in TEL2.findall(b[:250]): tels.append(a+bb)
    # 过滤 8 开头转接号
    tels=[x for x in tels if x[0] in '23569']
    if name and tels:
        records.append((name,tels[0],b[:40].strip()))

print('有效记录(名称+电话):',len(records))
for r in records[:20]: print('  ',r[0],'|',r[1])
