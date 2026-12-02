# -*- coding: utf-8 -*-
"""第三轮复核补充候选：覆盖前几批标记但首轮关键词未收录的特征。仅导出，不判定。"""
import csv, re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
SRC = r'<DELIVERABLES_DIR>\20261202_10000.csv'
OUT = r'<DELIVERABLES_DIR>\_v3_candidates_extra.txt'
_UNI = re.compile(r'\\u([0-9a-fA-F]{4})')
def dec(s):
    return _UNI.sub(lambda m: chr(int(m.group(1), 16)), s or '')
PAT = [
    ('包车', '包车运输'), ('包車', '包车运输'), ('接送', '接送服务'),
    ('劇院', '剧院'), ('剧院', '剧院'), ('Theatre', '剧院'), ('戲院', '戏院'), ('Cinema', '影院'),
    ('公園', '公园'), ('公园', '公园'), (' Park', '园区/公园'),
    ('養和', '养和堂医疗'), ('养和', '养和堂医疗'),
    ('游泳池', '泳池'), ('泳池', '泳池'), ('Swimming', '泳池'),
    ('大學', '大学'), ('University', '大学'), ('College', '学院'),
    ('學校', '学校'), ('培訓', '培训'), ('教育', '教育'), ('Education', '教育'),
    ('醫院', '医院'), ('Hospital', '医院'), ('衛生署', '政府卫生'),
    ('政府', '政府'), ('民政', '政府'), ('政務', '政府'), ('康文署', '政府'),
    ('食環署', '政府'), ('房屋署', '政府'), ('議員', '议员办'), ('辦事處', '办事处'),
    ('保險', '保险'), ('Insurance', '保险'),
    ('教堂', '教堂'), ('寺廟', '寺庙'), ('廟', '庙宇'),
    ('殯', '殡葬'), ('善終', '殡葬'),
    ('殮', '殡葬'), ('靈堂', '殡葬'),
]
rows = []
with open(SRC, 'r', encoding='utf-8-sig', newline='') as f:
    for i, r in enumerate(csv.DictReader(f), 1):
        name = dec(r.get('公司名稱', ''))
        low = name.lower()
        hits = [why for kw, why in PAT if kw.lower() in low]
        if hits:
            rows.append((i, r.get('類別', ''), name, '；'.join(dict.fromkeys(hits)), r.get('數據源', '')))
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('行号|类别|公司名|候选原因|来源\n')
    for x in rows:
        f.write('%d|%s|%s|%s|%s\n' % x)
from collections import Counter
c = Counter()
for x in rows:
    for why in x[3].split('；'):
        c[why] += 1
print('补充候选', len(rows), '->', OUT)
for k, v in c.most_common():
    print('  %s: %d' % (k, v))
