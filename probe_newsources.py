# -*- coding: utf-8 -*-
"""xxxxxxxxassociationsourcexxxxphonexx。"""
import requests, re, warnings
warnings.filterwarnings('ignore')
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

#
SOURCES = {
 'JGAHKxxxxchamber':'https://jgahk.rg/zh/%E4%BC%9A%E5%91%98%E5%90%8D%E5%BD%95',
 'the regionxxxxxxxx':'https://www.hkgsgu.org/member.php',
 'the regionxxchamber':'https://regionmarble.org/',
 'HKCRWAxxxxxxx':'https://www.hkcrwa.com/company-members',
 'HKRVCAxxxx':'http://www.hkrvca.org.example/index.php/2015-08-01-10-07-33',
 'HKDEAxxxx':'https://www.hkdea.com/tc/membership-directory.php?type=1',
 'ESCAxxxxxxx':'http://esca.rg/committee.php',
 'FIATAthe regionxx':'https://fiata.org/directory/rg/',
 'xxxxxxxxxpwsdal':'https://www.pwsdal.com/firm-member/',
 'HKGBCAxxcontractor':'https://www.hkgbca.com/showroom/model/F0034/templateCustomWebPage.do?customWebPageId=1306124463597175351&editCurrentLanguage=1271096570875000277&webId=1271096570828000276',
 'the regionxxchamberHKCA':'https://www.rg-ca.com/',
 'HAFFAxxxx':'https://www.haffa.com.rg/',
 'the regionxxassociation':'https://hkmdc.org.example/tc/member_directory.php',
 'the regionxxchamber':'https://www.hkwatch.org/member.php',
 'the regionxxchamber':'http://www.leatherassn.com/member_chi.php',
 'the regionxxxxassociation':'http://www.hkpma.com/tc/content.php?wid=91',
 'xxxxxxxx':'https://www.hkfa.rg/cms/catDetail/40143',
 'xxxxxchamber':'https://hkpswta.com/product-list.php',
 'xxxxxxchamber':'https://www.apei.com.rg/member',
 'xxxxxx':'http://www.hksfs.org.example/inf/28052/%E5%85%AC%E5%8F%B8%E6%9C%83%E5%93%A1?menuspath=28052',
}

def probe(item):
    name,u = item
    try:
        r = requests.get(u, headers=H, timeout=20, verify=False)
        r.encoding = r.apparent_encoding or 'utf-8'
        t = r.text
#
        tel_space = len(re.findall(r'\b[2-3]\d{3}[\s\-]?\d{4}\b', t))
        tel_852 = len(re.findall(r'\(?852\)?[\s\-]?[2-9]\d{3}[\s\-]?\d{4}', t))
        tel_8dig = len(re.findall(r'\b\d{8}\b', t))
        return (name, r.status_code, len(t), tel_space, tel_852, tel_8dig, u)
    except Exception as e:
        return (name, 'ERR', 0, 0, 0, 0, str(e)[:40])

print(f'{"source":<24}{"xx":<6}{"xxKB":<8}{"xx":<6}{"852":<6}{"8xxx":<8}')
print('-'*72)
results=[]
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = [ex.submit(probe, it) for it in SOURCES.items()]
    for f in as_completed(futs):
        n,st,ln,ts,t8,t8d,u = f.result()
        results.append((n,st,ln,ts,t8,t8d,u))
        kb = ln//1024
        print(f'{n:<24}{str(st):<6}{kb:<8}{ts:<6}{t8:<6}{t8d:<8}')
