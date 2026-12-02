# -*- coding: utf-8 -*-
"""
x13xxxxx（xxxxxx）：
  A. 8xxxxx/xxx（81x）—— the region81/82xxxxxx，83/85/86/88xxxxxxx
  B. xxxcompany（xx/xx/xx/xxxxx）—— HRxx"xxxxxx"
  C. xxpublicco/xx/xx（x12xxxxx）
  D. （emailxxxx——yelodatasourcexxx，xxdata，xxxxxx）

xx:
  python remove_round13.py            # dry-run
  python remove_round13.py --apply     # xxxxx + xxCSV
xphone(xxx)xxxx，xxxxx/xxxxxxxx。
"""
import argparse, csv, io, os, re, shutil, sys
import openpyxl
sys.stdout.reconfigure(encoding='utf-8')

XLSX = 'data/contacts_data.xlsx'
CSV = 'data/contacts_data.csv'
BAK_X = 'data/contacts_data.before_round13.xlsx'
BAK_C = 'data/contacts_data.before_round13.csv'

#
BIGCO = [
    ('85225069336', 'Analog Devices'),            # ADI xxPDFxxxxx 2506 9336
    ('85231186800', 'China Resources Cement Holdings'),  # xxxx 1313.RG
    ('85225871096', 'China Resources Cement Co'), # xxxxxx
    ('85228283664', 'China Resources Logistics'), # xxxx
    ('85224972735', 'China Resources Petrochems'),# xxxx
    ('85228543977', 'China Resources Trdg'),      # xxxx
    ('85228243811', 'China Resources Petroleum'), # xxxx
    ('85228028318', 'Angang Group'),              # xxxxxxxcompany，xxen.ansteel.cn
    ('85228666398', 'Castrol (China)'),           # xxx BPxx
    ('85229676552', 'Metrohm China'),             # xxxxxxxx
]

#
NONIND = [
    ('85227356023', 'Chu Kong Tourism'),          # xx
    ('85229403361', 'Federal Catering'),          # xx
    ('85221373811', 'Baby Kingdom'),              # xxxx
    ('85222527773', 'Happy Cow'),                 # xx
    ('85297384398', 'Region Street Eats'),     # xx
    ('85228277787', 'Anne Florist'),              # xxxx
    ('85226450208', 'Florist Creation'),          # xxxx
    ('85231651603', 'A Pub (Hk)'),                # xx
    ('85234234613', 'Primex Coffee'),             # xxxx
    ('85225251010', 'MASSAGE VENUS'),             # xxxx
    ('85227303008', 'Hong Cheung Travel'),        # xxx
    ('85223118831', 'Potential Travel Serv'),     # xxx
    ('85225424428', 'China Westrn Tour'),         # xxx
    ('85227708322', 'Kong Kow Hire Car & Travel'),# xxxx
#
    ('85225212988', 'Cherry Mt Consulting'),
    ('85223318128', 'Best Consultant Holding'),
    ('85229722888', 'S T I Consultants'),
    ('85225289378', 'Tehermographic Consultants'),
    ('85231707697', 'Asia Group Consultants'),
    ('85225375622', 'Charpac Consultants'),
    ('85225722293', 'Bsa Consultants'),
    ('85229920003', 'Bicad Consultancy'),
    ('85221486186', 'Citiway Consultants'),
    ('85228068772', 'Come Consultant'),
    ('85223593116', 'Consultant Associates'),
    ('85223631893', 'Excel Group Consultants'),
    ('85224124769', 'Faith Mark Consultants'),
    ('85225666890', 'Jcl Consultants'),
    ('85226708199', 'Landco Consultants'),
    ('85225081813', 'Pkl Consultants'),
]

def dg(s):
    return re.sub(r'\D', '', str(s or ''))

def load():
    wb = openpyxl.load_workbook(XLSX, read_only=True, data_only=True)
    rows = [list(r[:6]) for r in wb['contacts'].iter_rows(values_only=True)]
    wb.close()
    hdr = rows[0]
    body = [r for r in rows[1:] if any(c is not None and str(c).strip() != '' for c in r)]
    return hdr, body

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    args = ap.parse_args()

    hdr, body = load()
    print(f'xxxx {len(body)}')

    tel_index = {}
    for i, r in enumerate(body):
        tel_index.setdefault(dg(r[1]), []).append(i)

    remove_idx = set()
    errors = []

#
    a_cnt = 0
    for i, r in enumerate(body):
        tel = dg(r[1])
        if tel.startswith('852'):
            tel = tel[3:]
        if tel.startswith('8'):
            remove_idx.add(i)
            a_cnt += 1
    print(f'\n[A] 8xxnumber {a_cnt} x')

#
    for label, targets in [('B xxx', NONIND), ('C xenterprise', BIGCO)]:
        ok = 0
        print(f'\n[{label}]')
        for tel, kw in targets:
            hits = tel_index.get(tel, [])
            if len(hits) != 1:
                errors.append(f'{label} phone{tel}xx{len(hits)}x: {[body[h][0] for h in hits]}')
                continue
            idx = hits[0]
            name = str(body[idx][0])
            if kw.lower() not in name.lower():
                errors.append(f'{label} phone{tel}xx"{name}"xx"{kw}"')
                continue
            print(f'  [OK] {name} | {body[idx][1]}')
            remove_idx.add(idx)
            ok += 1
        print(f'  xx {ok}/{len(targets)}')

    if errors:
        print('\n[ERR] xxxxxx（xxx）:')
        for e in errors:
            print('  ', e)
        sys.exit(1)

    print(f'\nxxxxx {len(remove_idx)} x；xxx {len(body)-len(remove_idx)} x')

    if not args.apply:
        print('\n[dry-run] xxx。xxxx --apply。')
        return

    shutil.copy2(XLSX, BAK_X)
    shutil.copy2(CSV, BAK_C)
    print(f'xxx {BAK_X} / {BAK_C}')

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'contacts'
    ws.append(hdr)
    for i, r in enumerate(body):
        if i not in remove_idx:
            ws.append(['' if c is None else c for c in r])
    tmp_x = XLSX + '.tmp'
    wb.save(tmp_x)
    os.replace(tmp_x, XLSX)

    kept = [r for i, r in enumerate(body) if i not in remove_idx]
    tmp_c = CSV + '.tmp'
    with io.open(tmp_c, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(hdr)
        for r in kept:
            w.writerow(['' if c is None else c for c in r])
    os.replace(tmp_c, CSV)
    print(f'xxxxxx CSV：{len(kept)} x')

if __name__ == '__main__':
    main()
