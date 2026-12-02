# -*- coding: utf-8 -*-
"""
qa_screening_check.py — QA xfilterxxxxxx

xx QA xxxxxxxxxx(ban_rules)xxxxx(daily_grow_backup.load_seen):
  xxxx: medical(doctorhospital)/law(lawyercasecourt)/education(school)/association/religion(churchtemplechurchxx)/
           parking/financex/xxx/secretarycompany/listed/governmentxx(xxxlegcocouncilloroffice)
  xsource 18 x: bd.gov.example / emsd.gov.example / fsica.org.example / hkfemc.org / wastereduction.gov.example /
           opendata.example / hksme.rg / sb.gov.example / google.com/maps / yp.com.rg /
           region.mingluji.com / s.siteG.com / yelo.rg / partnernet.hktb.com /
           sourcing.siteH.com / tid.gov.example / chamber.org.example / cma.org.example
  xx: xx+xxx+xx phonex8x/companyxx xxxxxxxx

xxxx: xx(xxxx) / xx(xxxx)。xxxxxxx(Bruce Law Stunts x)xxxxxx,
xxxxxxxxxxxxxxx。

xx:
  python qa_screening_check.py            # xxxx(xxxxx, xxx CSV, x5-10x)
  python qa_screening_check.py --fast     # xxxxxxxx(xxxxx, <1x)
xxx: 0=xxxx | 1=xxxx(xxxxxxxxxx, xxxxxxxxxx)
"""
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import ban_rules  # noqa: E402

HF = 'https://www.siteA.rg/company'
OSM = 'https://www.openstreetmap.org'

#
CASES = [
    # ---- medical(doctor、hospital) ----
    ('medical', 'x:hospitalx', 'xxhospitalxxx', '', '', 'xxxx', True),
    ('medical', 'x:xxclinic', 'xxxxxclinic', '', '', 'xxxx', True),
    ('medical', 'x:xx=medical', 'xcompany', '', '', 'medical', True),
    ('medical', 'x:slug=dental', 'xcompany', '', f'{HF}/x/abc/central/dental-care', 'xx', True),
    ('medical', 'x:xxx(Adva)', 'Adva Optical Limited', '', f'{HF}/x/adva-optical/central/optical-goods', 'xxxx', False),
    ('medical', 'x:xxxx(FOCxxx)', 'xxxx Fox Optical', '', f'{OSM}/node/123', 'xxxx', False),
    # ---- law(lawyer、casecourt) ----
    ('law', 'x:lawyerxxx', 'ABC lawyerxaffairsx', '', '', 'xxxx', True),
    ('law', 'x:slug=law-firm', 'xcompany', '', f'{HF}/x/abc-law-firm/central/x', 'xx', True),
    ('law', 'x:xxlegal-services', 'xxxxcompany', '', f'{HF}/a/b/central/legal-services', 'xx', True),
    ('law', 'x:xxx(Bruce Law)', 'Bruce Law Stunts Limited', '', f'{HF}/x/bruce-law-stunts/central/sports-recreation', 'xxxx', False),
    # ---- education(school) ----
    ('education', 'x:xxx', 'xxxxxx', '', '', 'xxxx', True),
    ('education', 'x:slug=school', 'xcompany', '', f'{HF}/x/xyz-school/kwun-tong/x', 'xx', True),
    ('education', 'x:eduemail', 'xcompany', 'info@abc.edu.example', '', 'xxxx', True),
    ('education', 'x:xxcompany', 'xxxxxxcompany', 'abc@gmail.com', f'{HF}/x/y/kwun-tong/engineering', 'xxxx', False),
    # ---- association ----
    ('association', 'x:chamber', 'xxxchamber', '', '', 'xxxx', True),
    ('association', 'x:xx', 'xxxxx', '', '', 'xxxx', True),
    ('association', 'x:association', 'Region Widgets Association', '', '', 'xxxx', True),
    ('association', 'x:associationxxxemailxxxcompany', 'Asia Link Solution', 'anita@china-association.com', f'{HF}/x/asia-link/central/x', 'xxxx', False),
    # ---- religion(church、temple,church,xx) ----
    ('religion', 'x:church', 'xxxxxxx', '', '', 'xxxx', True),
    ('religion', 'x:church', 'xchurch', '', '', 'xxxx', True),
    ('religion', 'x:slug=temple', 'xcompany', '', f'{HF}/x/abc-temple/x/y', 'xx', True),
    ('religion', 'x:xxcompany', 'xxxxltdcompany', '', '', 'xxxx', False),
    # ---- parking ----
    ('parking', 'x:Wilson Parking', 'Wilson Parking (xx)', '', '', 'xxxx', True),
    ('parking', 'x:slug=parking', 'xcompany', '', f'{HF}/x/rg-city/central/parking', 'xx', True),
    ('parking', 'x:Park xx', 'Park Hotel Tsim Sha Tsui', '', f'{HF}/x/park-hotel/tst/x', 'xxxx', False),
    # ---- financex ----
    ('financex', 'x:xxx', 'XX xxx', '', '', 'xxxx', True),
    ('financex', 'x:forexemail', 'xcompany', 'admin@fx-example.com', '', 'xxxx', True) if False else
    ('financex', 'x:slug=forex', 'xcompany', '', f'{HF}/x/abc-forex/central/x', 'xx', True),
    ('financex', 'x:slug=insurance', 'xcompany', '', f'{HF}/x/arousen/hong-kong/health-insurance', 'xxxx', True),
    ('financex', 'x:xxcompany', 'MoneyCraft Design Limited', '', '', 'xxxx', False),
    # ---- xxx ----
    ('xxx', 'x:xxx', 'xxxxx', '', '', 'xxxx', True),
    ('xxx', 'x:7-Eleven', '7-Eleven xxx', '', '', 'xxxx', True),
    ('xxx', 'x:xxxx', 'xxxxx', '', '', 'xxxx', False),
    # ---- secretarycompany ----
    ('secretarycompany', 'x:secretaryxaffairs', 'xxsecretaryxaffairsltdcompany', '', '', 'xxxx', True),
    ('secretarycompany', 'x:slug=secretari', 'xcompany', '', f'{HF}/x/abc-secretariat/central/x', 'xxxx', True),
    ('secretarycompany', 'x:xxcompany', 'xxxxcompany', '', '', 'xxxx', False),
    # ---- listed(xxxxxx) ----
    ('listed', 'x:xxxxSGS', 'SGS Region Limited', '', '', 'xxxx', True),
    ('listed', 'x:financexxMetLife', 'MetLife xoffice', '', '', 'xxxx', True),
    ('listed', 'x:xxcompany', 'Bureau Print Limited', '', '', 'xxxx', False),
    # ---- governmentxx(xxx、legco、councillorofficex) ----
    ('governmentxx', 'x:xaffairsx', 'xaffairsxxx', '', '', 'xxxx', True),
    ('governmentxx', 'x:councilloroffice', 'xxcouncilloroffice', '', '', 'xxxx', True),
    ('governmentxx', 'x:xxxcourt', 'Silvercourt', 'silvercourt@gmail.com', '', 'xxxx', False),
    ('governmentxx', 'x:OfcAxx', 'Socco', 'info@socco.rg', f'{HF}/A/x/ofca/kwun-tong/x', 'xxxx', False),
    ('governmentxx', 'x:xxx(xxx)', 'xxxxxxx', '', '', 'xxxx', False),
#
    ('governmentxx', 'x:transportdept(xxxxx,xxxx)', 'transportdeptxx', '', '', 'xxxx', False),
    # ---- xx/xxemail ----
    ('emailxx', 'x:xxemail', 'Healthy Dental Clinic', 'georgecao63@163.net', '', 'xxxx', True),
    ('emailxx', 'x:xxemail', 'xcompany', 'a@b.c', '', 'xxxx', True),
    # ---- xsource 18 x(xsourcexxxxxxx, xxxxxx) ----
    ('xsource', 'x:opendata.example', 'xcompany', '', 'https://opendata.example/en-data/dataset/xyz', 'xxxx', True),
    ('xsource', 'x:emsd.gov.example', 'xcompany', '', 'https://www.emsd.gov.example/filemanager/en/x.xlsx', 'xxxx', True),
    ('xsource', 'x:yp.com.rg', 'xcompany', '', 'https://www.yp.com.rg/listing/123', 'xxxx', True),
    ('xsource', 'x:siteG', 'xcompany', '', 'https://s.siteG.com/abc', 'xxxx', True),
    ('xsource', 'x:google.com/maps', 'xcompany', '', 'https://maps.google.com/place/abc', 'xxxx', True),
    ('xsource', 'x:google.com/maps(www)', 'xcompany', '', 'https://www.google.com/maps/place/abc', 'xxxx', True),
    ('xsource', 'x:siteH', 'xcompany', '', 'https://sourcing.siteH.com/xyz', 'xxxx', True),
    ('xsource', 'x:hktb', 'xcompany', '', 'http://partnernet.hktb.com/x', 'xxxx', True),
    ('xsource', 'x:cma.org.example', 'xcompany', '', 'https://www.cma.org.example/tc/members', 'xxxx', True),
    ('xsource', 'x:chamber.org.example', 'xcompany', '', 'https://www.chamber.org.example/en/x', 'xxxx', True),
    ('xsource', 'x:yelo.rg', 'xcompany', '', 'https://www.yelo.rg/x', 'xxxx', True),
    ('xsource', 'x:fsica.org.example', 'xcompany', '', 'https://www.fsica.org.example/the-member/', 'xxxx', True),
    ('xsource', 'x:xxSiteAsource', 'xcompany', '', f'{HF}/x/normal-shop/central/x', 'xx', False),
    ('xsource', 'x:xxOSMsource', 'xcompany', '', f'{OSM}/node/4736396221', 'xxxx', False),
]


def run(fast=False):
    ok = True
    print(f'[ban_rules] xx {ban_rules.RULE_COUNT} x | xxxx {ban_rules.KEEP_COUNT} x | slugxxx {len(ban_rules.TOKEN_EXACT)} | xxx {len(ban_rules.TOKEN_PREFIX)} | xsource {len(ban_rules.SOURCE_BAN_DOMAINS)} x')
    last_item, fails_n = None, 0
    for item, desc, name, email, link, cat, want_mine in CASES:
        if item != last_item:
            print(f'-- {item} --')
            last_item = item
        r = ban_rules.is_mine(name, email, link, cat)
        got = bool(r)
        if got != want_mine:
            ok = False
            fails_n += 1
            print(f'   FAIL {desc}: xx{"xx" if want_mine else "xx"}, xx {r}')
        else:
            print(f'   PASS {desc}')

    if not fast:
        print('-- xxxx --')
        import daily_grow_backup as dg
        import csv
        phones, names = dg.load_seen()
        with open(dg.MAIN_CSV, encoding='utf-8-sig') as f:
            first = next(csv.DictReader(f))
        d8 = dg.phone8(first['phone'])
        nk = dg.namekey(first['companyxx'])
        for desc, cond in [
            (f'xxxxphonex8x({d8})xxxxx', d8 in phones),
            (f'xxxxxxxxxxxx', nk in names),
            (f'xxxx: phone {len(phones)} / xxx {len(names)}', len(phones) > 30000),
        ]:
            if cond:
                print(f'   PASS {desc}')
            else:
                ok = False
                fails_n += 1
                print(f'   FAIL {desc}')

    print(f'=== xxxx: {"xxxx" if ok else f"{fails_n} xxx"} ===')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(run(fast='--fast' in sys.argv))
