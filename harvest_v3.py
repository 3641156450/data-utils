# -*- coding: utf-8 -*-
"""抓取外网新发现的合规行业协会源，统一输出公司名+香港固话+来源链接。"""
import requests, re, sys, json, warnings, time
warnings.filterwarnings('ignore')
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed

H = {'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

def get(u, timeout=25):
    for _ in range(2):
        try:
            r = requests.get(u, headers=H, timeout=timeout, verify=False)
            if r.status_code == 200:
                r.encoding = r.apparent_encoding or 'utf-8'
                return r.text
        except Exception:
            time.sleep(1)
    return ''

def norm_phone(txt):
    """提取香港固话8位(2/3开头)或手机(5/6/9开头)，去掉传真。"""
    out = []
    # (852) xxxx xxxx / +852 xxxx xxxx / Tel: xxxx xxxx
    for m in re.finditer(r'(?:\+?\(?852\)?[\s\-]?)?([2-9]\d{3})[\s\-](\d{4})', txt):
        out.append(m.group(1)+m.group(2))
    for m in re.finditer(r'\b([2-9]\d{7})\b', txt):
        out.append(m.group(1))
    seen=set(); res=[]
    for p in out:
        if p not in seen and p[0] in '23569':
            seen.add(p); res.append(p)
    return res

def split_name(s):
    """分中英文名。"""
    zh = re.findall(r'[\u4e00-\u9fff][\u4e00-\u9fff0-9()（）·&\s]{1,40}', s)
    en = re.sub(r'[\u4e00-\u9fff()（）·]', ' ', s)
    en = re.sub(r'\s+', ' ', en).strip()
    zh = max(zh, key=len).strip() if zh else ''
    return en, zh

def mk(name, phone, addr, src, url, cat):
    en, zh = split_name(name)
    return {'company_en':en, 'company_zh':zh, 'name':(name or '').strip(),
            'phone':phone, 'address':addr, 'email':'', 'source':src,
            'source_url':url, 'category':cat}

# ============ 各源解析器 ============

def pwsdal():
    """港九罐头洋酒伙食行商会 - 表格 205家。"""
    u='https://www.pwsdal.com/firm-member/'
    t=get(u)
    if not t: return []
    s=BeautifulSoup(t,'lxml'); out=[]
    for tr in s.select('tr'):
        tds=[td.get_text(' ',strip=True) for td in tr.select('td')]
        if len(tds)<2: continue
        name=tds[1].strip(); addr=tds[2] if len(tds)>2 else ''
        telcell=' '.join(tds[3:]) if len(tds)>3 else ''
        # 取Tel后第一个号(避免Fax)
        m=re.search(r'Tel\s*:?\s*(\d{4}[\s\-]?\d{4})', telcell, re.I)
        phones=norm_phone(m.group(1)) if m else []
        if not phones: continue
        # 公司名去掉英文部分杂乱, 保留整串
        if len(name)<3: continue
        out.append(mk(name, phones[0], addr, '港九罐头洋酒伙食行商会', u, '食品贸易'))
    return out

def fiata():
    """FIATA香港物流目录 - li卡片+h3+dl dd。"""
    u='https://fiata.org/directory/hk/'
    t=get(u)
    if not t: return []
    s=BeautifulSoup(t,'lxml'); out=[]
    for li in s.select('li'):
        h3=li.select_one('h3')
        if not h3: continue
        name=h3.get_text(' ',strip=True)
        if not name or len(name)<3: continue
        dds=[d.get_text(' ',strip=True) for d in li.select('dd')]
        addr=dds[0] if dds else ''
        phone=''
        for d in dds:
            ps=norm_phone(d)
            if ps: phone=ps[0]; break
        if not phone: continue
        out.append(mk(name, phone, addr, 'FIATA国际货运代理协会香港', u, '物流货运'))
    return out

def crwa():
    """香港混凝土维修及防水协会 - 结构化文本。"""
    u='https://www.hkcrwa.com/company-members'
    t=get(u)
    if not t: return []
    s=BeautifulSoup(t,'lxml'); out=[]
    txt=s.get_text('\n',strip=True)
    lines=[x.strip() for x in txt.split('\n') if x.strip()]
    for i,ln in enumerate(lines):
        m=re.search(r'(?:電話\s*[:：]?\s*)?\(?852\)?[\s\-]*([2-9]\d{3}[\s\-]?\d{4})', ln)
        if not m: continue
        phone=norm_phone(m.group(1))
        if not phone: continue
        # 往前找公司名(中英文名相邻)
        name=''
        for j in range(i-1,max(-1,i-8),-1):
            if any(lines[j].startswith(k) for k in ['電話','傳真','電郵','網址','地址','小型工程','RGBC']):continue
            if re.search(r'[\u4e00-\u9fff]|[A-Za-z]{3}', lines[j]) and len(lines[j])>3:
                name=lines[j];break
        addr=next((lines[j].replace('地址','').strip() for j in range(max(0,i-8),i) if lines[j].startswith('地址')),'')
        if not name: continue
        out.append(mk(name, phone[0], addr, '香港混凝土维修及防水协会', u, '建筑工程'))
    return out

def marble():
    """香港云石商会 - 表格。"""
    u='https://hongkongmarble.org/'
    t=get(u)
    if not t: return []
    s=BeautifulSoup(t,'lxml'); out=[]
    for tr in s.select('tr'):
        tds=[td.get_text(' ',strip=True) for td in tr.select('td')]
        if len(tds)<3: continue
        name=tds[1].strip() if len(tds)>1 else ''
        addr=tds[2] if len(tds)>2 else ''
        telcell=' '.join(tds[3:])
        phones=norm_phone(telcell)
        # 优先(852)格式第一个
        if not phones: continue
        if len(name)<2 or name.isdigit(): continue
        out.append(mk(name, phones[0], addr, '香港云石商会', u, '石材加工'))
    return out

def dea():
    """香港工程装饰商会 - 卡片文本。"""
    u='https://www.hkdea.com/tc/membership-directory.php?type=1'
    t=get(u)
    if not t: return []
    s=BeautifulSoup(t,'lxml'); out=[]
    txt=s.get_text('\n',strip=True)
    lines=[x.strip() for x in txt.split('\n') if x.strip()]
    for i,ln in enumerate(lines):
        m=re.search(r'聯絡電話\s*[:：]?\s*(\d{4}[\s\-]?\d{4})', ln)
        if not m: continue
        phone=norm_phone(m.group(1))
        if not phone: continue
        name=lines[i-2] if i>=2 else ''
        if not name or '電話' in name: continue
        out.append(mk(name, phone[0], '', '香港工程装饰商会', u, '装饰工程'))
    return out

def esca():
    """环境卫生业界大联盟 - 电话在文本。"""
    u='http://esca.hk/committee.php'
    t=get(u)
    if not t: return []
    s=BeautifulSoup(t,'lxml'); out=[]
    txt=s.get_text('\n',strip=True)
    lines=[x.strip() for x in txt.split('\n') if x.strip()]
    for i,ln in enumerate(lines):
        m=re.search(r'電話\s*[:：]?\s*(\d{4}[\s\-]?\d{4})', ln)
        if not m: continue
        phone=norm_phone(m.group(1))
        if not phone: continue
        name=''
        for j in range(i-1,max(-1,i-6),-1):
            if not any(lines[j].startswith(k) for k in ['電話','傳真','電郵','網址','地址']):
                if re.search(r'[\u4e00-\u9fff]|[A-Za-z]{3}',lines[j]) and len(lines[j])>3:
                    name=lines[j];break
        if not name: continue
        out.append(mk(name, phone[0], '', '香港环境卫生业界大联盟', u, '清洁环卫'))
    return out

def hkgbca():
    """建筑承建商联会 - 分页(会员号5-540), 先抓当前页。"""
    base='https://www.hkgbca.com/showroom/model/F0034/templateCustomWebPage.do'
    common='editCurrentLanguage=1271096570875000277&webId=1271096570828000276'
    cids=['1306124463597175351','1306125680695176117']
    out=[]
    for cid in cids:
        u=f'{base}?customWebPageId={cid}&{common}'
        t=get(u)
        if not t: continue
        s=BeautifulSoup(t,'lxml')
        txt=s.get_text(' ',strip=True)
        # 模式: 编号+中文名+英文名+电话(xxxx xxxx)+传真
        for m in re.finditer(r'\d{2,3}([\u4e00-\u9fff][^A-Za-z]{2,30})([A-Z][A-Za-z&\.\,\' ]{3,60}?)(\d{4})\s*(\d{4})', txt):
            zh=m.group(1).strip(); en=m.group(2).strip()
            name=(en+' '+zh).strip()
            out.append(mk(name, m.group(3)+m.group(4), '', '香港建筑业承建商联会', u, '建筑工程'))
    return out

def hkca():
    """香港清洁商会。"""
    u='https://www.hk-ca.com/'
    t=get(u)
    if not t: return []
    s=BeautifulSoup(t,'lxml'); out=[]
    txt=s.get_text('\n',strip=True)
    lines=[x.strip() for x in txt.split('\n') if x.strip()]
    for i,ln in enumerate(lines):
        m=re.search(r'(?:電話|Tel)\s*[:：]?\s*(\d{4}[\s\-]?\d{4})', ln, re.I)
        if not m: continue
        phone=norm_phone(m.group(1))
        if not phone: continue
        name=lines[i-1] if i>=1 else ''
        if not name or any(k in name for k in ['電話','傳真','地址']): continue
        out.append(mk(name, phone[0], '', '香港清洁商会', u, '清洁服务'))
    return out

PARSERS = {
 'pwsdal':(pwsdal,'食品贸易'),
 'fiata':(fiata,'物流货运'),
 'crwa':(crwa,'建筑工程'),
 'marble':(marble,'石材加工'),
 'dea':(dea,'装饰工程'),
 'esca':(esca,'清洁环卫'),
 'hkgbca':(hkgbca,'建筑工程'),
 'hkca':(hkca,'清洁服务'),
}

if __name__=='__main__':
    only=sys.argv[1:] if len(sys.argv)>1 else None
    allrec=[]
    for k,(fn,cat) in PARSERS.items():
        if only and k not in only: continue
        try:
            r=fn()
            print(f'{k:<12} {len(r):4d} 条')
            allrec+=r
        except Exception as e:
            print(f'{k:<12} ERR {str(e)[:60]}')
    json.dump(allrec, open('data/new_sources_v3.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
    # 去重
    seen=set(); uniq=[]
    for x in allrec:
        if x['phone'] and x['phone'] not in seen:
            seen.add(x['phone']); uniq.append(x)
    print(f'\n总计 {len(allrec)} | 按电话去重 {len(uniq)}')
    json.dump(uniq, open('data/new_sources_v3_uniq.json','w',encoding='utf-8'), ensure_ascii=False, indent=1)
