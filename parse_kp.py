#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xx hkkp xxxxxxxxx：Company:...Tel:852-xxxx xx。xxxxxx。"""
import re, html, sys
sys.stdout.reconfigure(encoding="utf-8")

t=open('data/hkkp.html',encoding='utf-8',errors='ignore').read()
tt=re.sub(r'<[^>]+>',' ',html.unescape(t))
tt=re.sub(r'[ \t\xa0]+',' ',tt)
#
blocks=re.split(r'\bCompany\s*:',tt)[1:]
print('companyxx:',len(blocks))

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
#
        for a,bb in TEL2.findall(b[:250]): tels.append(a+bb)
#
    tels=[x for x in tels if x[0] in '23569']
    if name and tels:
        records.append((name,tels[0],b[:40].strip()))

print('xxxx(xx+phone):',len(records))
for r in records[:20]: print('  ',r[0],'|',r[1])
