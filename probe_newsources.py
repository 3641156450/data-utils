# -*- coding: utf-8 -*-
"""实测外网新发现的协会源可达性与电话产能。"""
import requests, re, warnings
warnings.filterwarnings('ignore')
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

# 新发现的源(都不在HR点名清单)
SOURCES = {
 'JGAHK珠宝首饰商会':'https://jgahk.hk/zh/%E4%BC%9A%E5%91%98%E5%90%8D%E5%BD%95',
 '香港金银首饰工商总会':'https://www.hkgsgu.org/member.php',
 '香港云石商会':'https://hongkongmarble.org/',
 'HKCRWA混凝土维修防水':'https://www.hkcrwa.com/company-members',
 'HKRVCA制冷空调':'http://www.hkrvca.org.hk/index.php/2015-08-01-10-07-33',
 'HKDEA工程装饰':'https://www.hkdea.com/tc/membership-directory.php?type=1',
 'ESCA环境卫生大联盟':'http://esca.hk/committee.php',
 'FIATA香港物流':'https://fiata.org/directory/hk/',
 '港九罐头洋酒伙食行pwsdal':'https://www.pwsdal.com/firm-member/',
 'HKGBCA建筑承建商':'https://www.hkgbca.com/showroom/model/F0034/templateCustomWebPage.do?customWebPageId=1306124463597175351&editCurrentLanguage=1271096570875000277&webId=1271096570828000276',
 '香港清洁商会HKCA':'https://www.hk-ca.com/',
 'HAFFA货运物流':'https://www.haffa.com.hk/',
 '香港模具协会':'https://hkmdc.org.hk/tc/member_directory.php',
 '香港表厂商会':'https://www.hkwatch.org/member.php',
 '香港皮业商会':'http://www.leatherassn.com/member_chi.php',
 '香港塑胶机械协会':'http://www.hkpma.com/tc/content.php?wid=91',
 '傢俬装饰厂商总会':'https://www.hkfa.hk/cms/catDetail/40143',
 '水喉洁具业商会':'https://hkpswta.com/product-list.php',
 '摄影器材进口商会':'https://www.apei.com.hk/member',
 '表面处理学会':'http://www.hksfs.org.hk/inf/28052/%E5%85%AC%E5%8F%B8%E6%9C%83%E5%93%A1?menuspath=28052',
}

def probe(item):
    name,u = item
    try:
        r = requests.get(u, headers=H, timeout=20, verify=False)
        r.encoding = r.apparent_encoding or 'utf-8'
        t = r.text
        # 数电话: 香港固话xxxx xxxx 或 8位连写
        tel_space = len(re.findall(r'\b[2-3]\d{3}[\s\-]?\d{4}\b', t))
        tel_852 = len(re.findall(r'\(?852\)?[\s\-]?[2-9]\d{3}[\s\-]?\d{4}', t))
        tel_8dig = len(re.findall(r'\b\d{8}\b', t))
        return (name, r.status_code, len(t), tel_space, tel_852, tel_8dig, u)
    except Exception as e:
        return (name, 'ERR', 0, 0, 0, 0, str(e)[:40])

print(f'{"源":<24}{"状态":<6}{"页面KB":<8}{"固话":<6}{"852":<6}{"8位数字":<8}')
print('-'*72)
results=[]
with ThreadPoolExecutor(max_workers=8) as ex:
    futs = [ex.submit(probe, it) for it in SOURCES.items()]
    for f in as_completed(futs):
        n,st,ln,ts,t8,t8d,u = f.result()
        results.append((n,st,ln,ts,t8,t8d,u))
        kb = ln//1024
        print(f'{n:<24}{str(st):<6}{kb:<8}{ts:<6}{t8:<6}{t8d:<8}')
