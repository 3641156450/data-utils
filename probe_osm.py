#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xx OpenStreetMap Overpass：the regionxphonexenterprisePOIxxxxx。xx。"""
import sys, requests, json
sys.stdout.reconfigure(encoding="utf-8")
P={"http":"http://127.0.0.1:7890","https":"http://127.0.0.1:7890"}
ENDPOINTS=[
 "https://overpass-api.de/api/interpreter",
 "https://overpass.kumi.systems/api/interpreter",
 "https://overpass.nchc.org.tw/api/interpreter",
]
#
BBOX="22.15,113.82,22.56,114.44"
Q=f'''[out:json][timeout:120];
(
  nwr["phone"]({BBOX});
  nwr["contact:phone"]({BBOX});
);
out center;'''

for ep in ENDPOINTS:
    try:
        r=requests.post(ep,data={"data":Q},proxies=P,timeout=150)
        print(ep.split('/')[2],"status",r.status_code,"len",len(r.content))
        if r.status_code==200:
            d=r.json()
            els=d.get("elements",[])
            print("  xxxx:",len(els))
#
            both=[e for e in els if e.get("tags",{}).get("name") and (e["tags"].get("phone") or e["tags"].get("contact:phone"))]
            print("  xxx+phone:",len(both))
            for e in both[:12]:
                t=e["tags"]
                print("   ",t.get("name"),"|",t.get("phone") or t.get("contact:phone"),"|",t.get("shop") or t.get("office") or t.get("craft") or t.get("amenity"))
            break
    except Exception as ex:
        print(ep.split('/')[2],"ERR",type(ex).__name__,str(ex)[:70])
