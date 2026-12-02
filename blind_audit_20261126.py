# -*- coding: utf-8 -*-
"""独立盲审: 不用 ban_rules, 用人工关键词清单全量扫桌面成品
用法: python blind_audit_20261126.py [xlsx路径]
"""
import re, sys, json
import openpyxl

WB = sys.argv[1] if len(sys.argv) > 1 else r'<DESKTOP_DIR>\hk_contacts_deliver_60000.xlsx'

# 独立关键词表(繁简英全列, 覆盖上司全部行业) — 与 ban_rules 无关
GROUPS = {
 '医疗': [r'醫院', r'医生', r'醫生', r'診所', r'诊所', r'牙醫', r'牙科', r'中醫', r'中医',
        r'診療', r'医务', r'醫務', r'clinic', r'hospital', r'dental', r'medical',
        r'healthcare', r'藥房', r'药房', r'藥業', r'兽医', r'獸醫', r'vet\b',
        r'物理治療', r'脊醫', r'nursing home', r'護老院', r'安老院'],
 '法律': [r'律師', r'律师', r'律师事务所', r'法律', r'solicitor', r'lawyer',
        r'law firm', r'\blegal\b', r'attorney', r'barrister', r'法庭'],
 '教育': [r'小學', r'小学', r'中學', r'中学', r'學校', r'学校', r'幼稚園', r'幼儿园',
        r'幼兒園', r'書院', r'书院', r'學院', r'学院', r'大學', r'大学', r'教育中心',
        r'補習', r'补习', r'教學', r'教学', r'nursery', r'kindergarten', r'school',
        r'college', r'academy', r'tutorial', r'education', r'university',
        r'留學', r'留学', r'校舍', r'培訓中心', r'培训中心', r'學習', r'学习'],
 '協會': [r'協會', r'协会', r'學會', r'学会', r'公會', r'公会', r'聯會', r'联会',
        r'總會', r'总会', r'charity', r'慈善', r'基金會', r'基金会', r'聯盟',
        r'association', r'聯誼', r'互助社'],
 '宗教': [r'教會', r'教会', r'教堂', r'佛教', r'基督教', r'天主教', r'church',
        r'temple', r'monastery', r'佛堂', r'道觀', r'清真', r'寺院', r'禪', r'禅',
        r'宣道會', r'浸信會', r'長老會', r'循道', r'播道會', r'靈糧堂'],
 '停车场': [r'停車場', r'停车场', r'泊車', r'parking', r'carpark', r'car park', r'代客泊車'],
 '金融': [r'銀行', r'银行', r'金融', r'證券', r'证券', r'期貨', r'期货', r'外匯',
        r'外汇', r'貸款', r'贷款', r'財務公司', r'财务公司', r'保險', r'保险',
        r'\bbank\b', r'finance', r'securities', r'insurance', r'forex', r'loan',
        r'按揭', r'mortgage', r'\bcredit\b', r'兌換', r'兑换', r'找換'],
 '连锁店': [r'大家樂', r'大快活', r'麥當勞', r'麦当劳', r'\bKFC\b', r'肯德基', r'星巴克',
        r'Starbucks', r'7-ELEVEN', r'7-11', r'便利店', r'Delifrance', r'Genki',
        r'Jollibee', r'Maxim', r'美心', r'譚仔', r'吉野家', r'海底撈', r'Subway',
        r'Pizza Hut', r'必勝客', r'McDonald', r'Pacific Coffee', r'H&M', r'\bZARA\b',
        r'UNIQLO', r'優衣庫', r'Mannings', r'萬寧', r'屈臣氏', r'Watsons', r'惠康',
        r'Wellcome', r'百佳', r'ParknShop', r'HKTVmall'],
 '秘书公司': [r'秘書', r'秘书', r'secretaria', r'公司註冊', r'公司注册',
        r'company registration', r'corporate service', r'企業服務', r'企业服务',
        r'會計師', r'会计师', r'\bCPA\b', r'accounting firm', r'審計', r'审计'],
 '政府机构': [r'政府', r'立法會', r'立法会', r'議員', r'议员', r'管理處', r'管理处',
        r'民政', r'政務', r'政务', r'入境事務', r'稅務', r'税务', r'警署', r'警察',
        r'郵政局', r'郵局', r'紀律部隊', r'公營', r'\bcourt\b', r'\bhouse\b'],
 '上市公司': [r'控股有限公司', r'匯豐', r'汇丰', r'\bHSBC\b', r'東亞銀行', r'中國銀行',
        r'恒生銀行', r'恒基兆業', r'新鴻基', r'長江實業', r'長江和記', r'騰訊',
        r'\b小米\b', r'阿里巴巴', r'Hang Seng', r'Bank of China', r'SEHK',
        r'港交所', r'HKEX', r'上市'],
 '禁源域名': [r'yp\.com\.hk', r'yellowpages', r'openrice', r'hktdc', r'tdctrade',
        r'貿發局', r'厂商會', r'廠商會', r'黃頁', r'黄页'],
}

rows = []
wb = openpyxl.load_workbook(WB, read_only=True)
ws = wb[wb.sheetnames[0]]
header = None
for i, row in enumerate(ws.iter_rows(values_only=True)):
    if i == 0:
        header = list(row)
        continue
    d = {header[j]: ('' if v is None else str(v).strip()) for j, v in enumerate(row[:len(header)])}
    rows.append(d)
wb.close()
print('总行数:', len(rows))

hits = {}
for gname, pats in GROUPS.items():
    lst = []
    for idx, r in enumerate(rows):
        text = r['公司名稱'] + ' || ' + r['來源鏈接'] + ' || ' + r['類別']
        for p in pats:
            m = re.search(p, text, re.I)
            if m:
                lst.append((idx, m.group(0), r))
                break
    hits[gname] = lst
    print(f"{gname:<8} 命中 {len(lst)}")
    for idx, w, r in lst[:8]:
        print(f"   [{idx}] 词={w!r} | {r['公司名稱'][:34]} | {r['電話']} | 源={r['數據源'][:12]} | 類={r['類別'][:14]} | link={r['來源鏈接'][:48]}")

json.dump({g: [[i, w, r['公司名稱'], r['電話'], r['來源鏈接']] for i, w, r in v]
           for g, v in hits.items()},
          open('data/blind_audit_20261126.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('存档 data/blind_audit_20261126.json')
