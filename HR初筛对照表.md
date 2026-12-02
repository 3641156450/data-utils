# HR 初筛要求对照表（权威规则依据文档）

> 更新: 2026-12-02。本文档是备用池每日采集/交付的**规则依据**，上司每次改要求，先改这里再改规则。
> 2026-12-02 逐字修订：本节「一、上司原话逐字版」为**一字不改的原文存档**，含换行/繁简/标点/截图可见文字；所有推断、转述、归纳移入「一之二」，不再混入原话。

## 一、上司原话逐字版（权威一手，一字不改）

> 以下 8 条按用户 2026-12-01/12-02 转述的上司原话逐字录入。刻意保留原文的换行、繁简混用、空格与标点，不做加粗、不做改写、不补字。第 8 条截图只记图里**可见**的字。

**1.**

```
工作内容是收集香港中小企业的固话、手机号，邮箱。不需要香港黄页、金融业、秘书公司、学校、政府机构，以及上市公司。所提供的数据都需要自行先去重，数据源需要自己找，我们不提供。
```

**2.**

```
如果只有邮箱、没电话的数据我们是不需要的，电话是必需的，如果邮箱不方便采集，可以不提供。
同一间公司有多个号码，或同一公司有多间分店，都只计算为1条数据。
```

**3.**

```
我们没有指定的网址，最好都是实业，可以自己寻找数据源先自行爬取，有数据联系提供excel 表即可
```

**4.**

```
不需要的网站
```

附图「不需要的網站list」25 行表格，逐字抄录如下（含原图拼写，不纠错；空栏标「〔空〕」）：

| 名稱名稱 | 來源類型 | 網址 |
|---|---|---|
| 香港屋宇署注册小型工程承建商名册 | 政府註冊名冊 (屋宇署) | https://www.bd.gov.hk/en/resources/online-tools/registers-search/registrationsearch.html |
| 香港屋宇署注册一般建筑承建商名册 | 政府註冊名冊 (屋宇署) | https://www.bd.gov.hk/en/resources/online-tools/registers-search/registrationserach.html |
| 香港机电工程署注册电力承建商名册 | 政府註冊名冊 (EMSD) | https://www.emsd.gov.hk/filemanager/en/content_458/dataset/registered_electrical_contractor.xlsx |
| 香港机电工程署注册气体工程承办商名册 | 政府註冊名冊 (EMSD) | https://www.emsd.gov.hk/filemanager/en/content_227/dataset/overall_rgccsv |
| 香港机电工程署注册升降机及自动梯承办商名册 | 政府註冊名冊 (EMSD) | https://www.emsd.gov.hk/ |
| EMSD 注册电业承办商 | 政府註冊名冊 (EMSD) | https://www.emsd.gov.hk/filemanager/en/content_458/dataset/registered_electrical_contractor.xlsx |
| EMSD 注册车辆维修工场 | 政府註冊名冊 (EMSD) | https://www.emsd.gov.hk/filemanager/en/content_650/dataset/registered_vehicle_maintenance_workshops.csv |
| EMSD 注册气体工程承办商 | 政府註冊名冊 (EMSD) | https://www.emsd.gov.hk/filemanager/en/content_227/dataset/overall_rgccsv |
| EMSD 公开注册名册 | 政府註冊名冊 (EMSD) | https://www.emsd.gov.hk/ |
| 香港消防设备商会 FSICA 会员名录 | 商會會員名錄 (FSICA) | https://www.fsica.org.hk/the-member/life-and-corporate-members/ |
| 香港机电商会 HKFEMC 会员名录 | 商會會員名錄 (HKFEMC) | https://hkfemc.org/member |
| 香港环保署香港收集商及回收商名录 | 政府回收名錄 (環境保護署) | https://www.wastereduction.gov.hk/en-hk/industry-support/hong-kong-collector-recycler-directory |
| Buildings Department 注册承建商/专业人士公司 | 政府開放數據 | https://data.gov.hk/en-data/dataset/hk-bd-opendata-register-of-buildings-department |
| DH 持牌药商 | 政府牌照名冊 | https://data.gov.hk/en-data/dataset/hk-dh-dh-do-hk-do-licensed-drug-dealer |
| HAD 持牌酒店及宾馆 | 政府牌照名冊 | https://data.gov.hk/en-data/dataset/hk-had-json1-licensed-hotels-and-guesthouses |
| Marine Department 香港航运目录 | 政府目錄 | https://data.gov.hk/en-data/dataset/hk-md-mardep-shipping-directory-of-hong-kong |
| OFCA 无线电经销商牌照 | 政府牌照名冊 | https://data.gov.hk/en-data/dataset/hk-ofca-ofca-dataset-2 |
| Security Bureau 持牌保安公司 | 政府牌照名冊 | https://data.gov.hk/en-data/dataset/hk-sb-sbsgia-sb-sbsgia-sec-com-list |
| 香港中小企業聯合會 | 中小企平台 | https://www.hksme.hk/about_name |
| 香港保安及护卫管理委员会持牌安防系统公司名册 | 政府牌照名冊 | 〔空〕 |
| 香港通讯事务管理局无线电商牌照名册 | 政府牌照名冊 | 〔空〕 |
| Google Maps 香港公开商家资料 | 公開商家資料 | https://www.google.com/maps |
| 香港黄页 | 公開商家資料 | https://www.yp.com.hk |
| 香港工商企业名录 | 公開商家資料 | https://hongkong.mingluji.com |
| OpenRice | 公開商家資料 | 外賣App |

**5.**

```
以下行业及来源的数据均无需采集，且需自行提前去重：
医疗（医生、医院）、法律（律师、立案法庭）、教育（学校）、宗教（教堂）、金融、秘书公司、上市公司，以及政府机构（含立法会、议员办事处等）、香港黄页数据，OpenRice 数据我们已有，是不需要的
```

**6.**

```
不需要的網站數據
序號	網站
1	https://www.bd.gov.hk
2	https://www.emsd.gov.hk
3	https://www.fsica.org.hk
4	https://hkfemc.org
5	https://www.wastereduction.gov.hk
6	https://data.gov.hk
7	https://www.hksme.hk
8	https://www.sb.gov.hk
9	https://www.google.com/maps
10	https://www.yp.com.hk
11	https://hongkong.mingluji.com
12	https://s.openrice.com
13	https://www.yelo.hk
14	http://partnernet.hktb.com
15	https://sourcing.hktdc.com
16	https://www.tid.gov.hk
17	https://www.chamber.org.hk
18	https://www.cma.org.hk
```

**7.**

```
需要同你之前提交過的數據去重，并且要是新數據源
```

**8.（截图，15:47）**

图中可见文字逐字：

```
和佢解樣，因為佢數據有很多我們唔需要的行業同我哋數據嚴重
```

⚠️ 截图在「嚴重」处**被截断**，后面字在图里看不到。不要把它当成完整原话。

## 一之二、推断与转述（非原话，禁止混入第一节）

1. 第 8 条截图末尾被截断，「嚴重」后按上下文**推断**是「重複」（严重重复）。这是推断，不是图上可见的字。据此把半价理由理解为：行业不符 + 数据重复。
2. 转述版补充（早前记录，上司另次说过，规则按更严执行，不删）：協會、停车场、连锁店、宗教（寺庙/教会/佛教，不止教堂）亦属禁项。第 5 条原话未逐字列出这四类，但既有规则已覆盖且从未误伤实业，维持拦截。
3. 第 4 条截图（1c7a20b7…）25 行已逐字录进第一节。它与第 6 条 18 站是**互补关系**（我的分析）：25 行是具体数据集/具体页面，18 站是域名级汇总；25 行里的 bd/emsd/fsica/hkfemc/wastereduction/data.gov.hk/hksme/google maps/yp/mingluji/openrice 全部落在 18 站域名内。25 行里「香港保安及护卫管理委员会」「香港通讯事务管理局」两行网址栏为空，无法从图判定域名，按业务归属理解分别为 sb.gov.hk / ofca 相关（推断，非原话）。第 6 条 18 站里的 sourcing.hktdc / chamber / cma / tid 未在 25 行出现，仍按上司原话照拦。
4. 「新数据源」口径歧义（新站 vs 新号）、产能矛盾（纯新源约 4.6k）——是我基于数据的分析，不是上司原话，见缺口 B 处置。

## 二、禁源网站清单（HR 官方 18 站，逐条核对原文第 6 条）

| # | 上司原话网址 | 域名（规则键） | 类型 |
|---|---|---|---|
| 1 | https://www.bd.gov.hk | bd.gov.hk | 政府注册名册（屋宇署） |
| 2 | https://www.emsd.gov.hk | emsd.gov.hk | 政府注册名册（机电署） |
| 3 | https://www.fsica.org.hk | fsica.org.hk | 商会会员名录（消防工程会） |
| 4 | https://hkfemc.org | hkfemc.org | 商会会员名录（机电商联会） |
| 5 | https://www.wastereduction.gov.hk | wastereduction.gov.hk | 政府回收名录（环保署） |
| 6 | https://data.gov.hk | data.gov.hk | 政府开放数据（含 DH/HAD/Marine/OFCA/SB 全部数据集） |
| 7 | https://www.hksme.hk | hksme.hk | 中小企平台 |
| 8 | https://www.sb.gov.hk | sb.gov.hk | 政府牌照名录（保安局） |
| 9 | https://www.google.com/maps | google.com/maps | 公开商家资料（仅封 /maps 路径） |
| 10 | https://www.yp.com.hk | yp.com.hk | 香港黄页 |
| 11 | https://hongkong.mingluji.com | mingluji.com | 工商企业名录 |
| 12 | https://s.openrice.com | openrice.com | OpenRice（公司已有） |
| 13 | https://www.yelo.hk | yelo.hk | 公开商家资料 |
| 14 | http://partnernet.hktb.com | partnernet.hktb.com | 旅发局 |
| 15 | https://sourcing.hktdc.com | sourcing.hktdc.com | 贸发局 |
| 16 | https://www.tid.gov.hk | tid.gov.hk | 工贸署 |
| 17 | https://www.chamber.org.hk | chamber.org.hk | 总商会 |
| 18 | https://www.cma.org.hk | cma.org.hk | 厂商会 |

**核对结论：18/18 全部已在 `ban_rules.SOURCE_BAN_DOMAINS`**，来源链接域名命中即整条判雷，优先级高于误报保护词。主表/备用池 0 条踩禁源（历史政府源 3 万条只在查重底账和原始 jsonl，从未进交付管道）。

## 三、行业禁项 → 拦截机制映射

| 上司禁项（原话归类） | 拦截机制（ban_rules 内规则） | 覆盖面 |
|---|---|---|
| 医疗（医生医院） | CAT_BAN + EXTRA_TRAD_MED + R5_MED + R7_SIMP/R7_EN + NAME_WIDE + MED_GAP_20261126B + PHARMA2_20261201 + slug medic*/dental/clinic/doctor/optom/physio + 分类 medical-treatments | **强**（名/邮箱/链接/类别/URL 五维） |
| 法律（律师、立案法庭） | CAT_BAN 律/法律/legal/law + LAW 正则 + NAME_WIDE + LAW_GAP_20261126B + LAW2_20261201 + slug law/lawyer + 分类 legal-services + GOV_WIDE 法院/裁判处 | **强** |
| 教育（学校） | CAT_BAN + NAME_WIDE + SCHOOL_20261126 + EDU_GAP_20261126B + EDU2_20261201 + slug academy/school/kindergarten/tutor + R5_EDU_MAIL(@edu.hk) + 分类 training-programs | **强** |
| 宗教（教堂；转述扩寺庙/教会/佛教） | R5_REL + NAME_WIDE + REL_GAP_20261126B + REL2_20261201 + slug church/temple/mission | **强** |
| 金融业 | R5_FIN + R7B 金融巨头 + NAME_WIDE + HR_GAP_20261124 + FIN_GAP_20261126B + FIN2_20261201 + slug bank/forex/insurance/mortgage/pawn + 分类 banks-financial-services | **强** |
| 秘书公司 | NAME_WIDE 秘書/公司註冊 + CORPSVC_GAP_20261126B（会计审计同拦）+ slug secretaria/account*/auditor | **强** |
| 上市公司 | 名单制：R5_GIANT + R7B + LISTED_20261126（汇丰/腾讯/中电/国航…）+ LISTED_B_20261126B（控股公司系） | **名单制**，发现新巨头往对应脚本加词即生效 |
| 政府机构（含立法会/议员办事处/管理处） | GOV_WIDE + GOV_GAP_20261126B + GOV2_20261201 + R5_GOV + 政府源已在禁源清单 | **强** |
| 香港黄页 / OpenRice | 禁源清单 yp.com.hk / openrice.com + 每日源清单不含这两站 | **强** |
| 协会/停车场/连锁店（转述补充） | ASSOC_GAP_20261126B + PARK_GAP_20261126B + CHAIN_GAP_20261126B + CHAIN_20261124 + CHAIN2_20261201 | **强/名单制**（连锁品牌名单无法穷举，见缺口 A） |
| 提前去重（第 1/5 条） | R2 查重：电话尾 8 位 + 名字键，对照主表/纯池 + 本轮内部互查；交付前 suppression_filter 抑制表 | **强**（但存量池自身同名去重有缺口 A） |

## 四、逐条落地核对表（2026-12-01 逐条分析结论）

| 原话条 | 要求 | 现有机制 | 状态 | 缺口/处置 |
|---|---|---|---|---|
| 1 | 收中小企业固话/手机/邮箱；禁黄页/金融/秘书/学校/政府/上市；自行去重；源自找 | 九源自找 + R1/R2 + 抑制表 | ✅ 覆盖 | — |
| 2a | 电话必需，只有邮箱不要；邮箱可不提供 | R3 电话格式/E.164 硬校验；邮箱可空 | ✅ 覆盖 | 池内电话为空 0 条，邮箱为空 25110 条（允许） |
| **2b** | **同一公司多个号码 / 多间分店只算 1 条** | R2 名字键只对「本轮新增」互查 + 对照主表/纯池 | ⚠️ **缺口 A** | 池内存量 **131 组同名不同号**（262 行）未被剔；且全为连锁品牌分店（Watson's Wine / Fotomax / Marks & Spencer / Chow Sang Sang / agnès b…），连锁本属禁行业但 CHAIN 名单未盖全。处置见下 |
| 3 | 无指定网址、最好实业、自行爬取、excel 交付 | 九源 + 实业类目 + 抑制表 → excel | ✅ 覆盖 | — |
| 4 | 截图 25 行不需要网站 | 全部落在第 6 条 18 站域名内 | ✅ 覆盖 | 18/18 已入 SOURCE_BAN_DOMAINS |
| 5 | 禁行业 + 禁来源 + 提前去重 | R1 全规则 + 禁源域 + R2 | ✅ 覆盖 | — |
| 6 | 18 站清单 | SOURCE_BAN_DOMAINS 18 站 | ✅ 覆盖 | 见第二节逐条核对 |
| **7** | **与之前提交过的数据去重 + 要新数据源** | 抑制表 60000 已交付号（池内重叠 0） | ✅ 去重 / ⚠️ **缺口 B** | 已交付 6 万条 100% 来自老四源（Overture 35406 + HotFrog 23285 + OSM 822 + Opendi 487）；新源 TripAdvisor/Kompass/商场 从未进交付件。处置见下 |
| 8 | 半价理由 = 行业不符 + 数据严重重复 | 即缺口 A（同名多号=重复）+ 缺口 B（老源重复） | ✅ 已定位 | 与 2026-12-01 半价复盘一致 |

### 缺口 A 处置（同名多号 / 连锁分店只算 1 条）— ✅ 2026-12-01 已落地
1. ✅ **交付前抑制表加「同名只留 1 条」**：`suppression_filter.filter_rows(dedup_company=True 默认开)` 已加公司名键去重——同一 `namekey` 只保留第一条，电话不同也只算 1 条。实测池 42529 → 剔 131 组同名多号 → 净 42398；不动存量池（保护已全绿）。
2. ✅ **R1 补连锁品牌名单**：新增 `ban_rules.py:CHAIN_BRANDS_20261201`（18 品牌全称，只查 name，走 KEEP 前置）。实测 18/18 命中、5 个实业名误伤 0、56 用例回归全绿。涵盖 Watson's Wine / Oliver's / Fotomax / Marks & Spencer / Brooks Brothers / agnès b / Parsons Music / Staccato / SK-II / Chow Sang Sang / Pandora / Timberland / LensCrafters / Dr. Martens / Sushiro / Victorinox / Jumpin Gym。
3. ⏳ 每日任务 R2「存量池自身同名互查」：待并入 automation prompt（当前 R2 只查主表/纯池 + 本轮新增，不查备用池自身；实际防线由第 1 项交付前过滤兜住）。

### 缺口 B 处置（新数据源）— ✅ 2026-12-01 已落地（含产能约束说明）
1. ✅ `suppression_filter` 新增 `--require-new-source`：老源从已交付 6 万条自动推导（Overture/HotFrog/OSM/Opendi 四源），命中老源整源剔除；`--known-source-file` 可指定源清单。
2. ✅ 源分布核对：过滤器自动打印交付件各源占比并标注「新源/老源(已提交)」，供上线对账。
3. ⚠️ **产能约束（须向上游如实说明）**：实测 `--require-new-source` 模式下池 42529 → 净 **4660**（TripAdvisor 2634 + Kompass 1511 + 商场 515）。即"纯新源"当前只有约 4.6k，凑不满 6 万。上司第 7 条「新数据源」与 6 万量级存在天然矛盾——建议交付策略：新源优先全量入（4.6k 必进）+ 老源中未撞已交付抑制表的补充（池内老源 3.8 万与 6 万已交付 0 重号，是干净新号，只是同源于老站）。**同站≠同数据**，抑制表已保证不重号；"新数据源"按"未提交过的号"理解则满足，按"未提交过的站"理解则只有 4.6k。此口径歧义须向上游确认。

## 五、每日任务的初筛链路（自动执行，无需人工）

凌晨 1 点任务（`daily_grow_backup.py`）每条新记录入库前依次过：

1. **起飞前自检**：跑 `hr_screening_check.py`，规则回归不过 → 定位修规则 → 重跑全绿再入库
2. **三重查重**：电话尾 8 位 + 名字键，撞上任何已有数据 → 丢弃（本次补：备用池自身同名也查）
3. **禁雷引擎** `ban_rules.is_mine(名字, 邮箱, 链接, 类别)`：类别禁项 → 禁源 18 站 → 邮箱域铁证 → 误报保护词 → 行业正则（含字段作用域）→ URL slug 分词 → 官方分类尾段；电话 E.164 结构性无效剔除
4. **每日限额**：单次运行新增上限 10,000 条，备用池本身不设上限
5. **入库后自动同步 D 盘 SQLite 库**（`db_sync.py`，幂等）
6. **交付前** `suppression_filter.py`：抑制表（已交付 6 万 + 客户库/哈希）+ 同名只留 1 + 新源优先 + 源分布核对

被拦记录**不记 seen**：规则以后增强时，历史被拦记录自动重新过筛，不会漏。

## 六、自检与维护

```bash
# 规则回归自检（56 个用例：每条 HR 要求正例必须拦、已知误报必须放行）
python hr_screening_check.py          # 完整版（含去重基线验证）
python hr_screening_check.py --fast   # 纯规则版（<1秒，每日任务自动跑）

# 同名多号核查（第 2 条）
python -X utf8 -c "import csv,re,collections; g=collections.defaultdict(set); [g[re.sub(r'[^a-z0-9\u4e00-\u9fff]','',r['公司名稱'].lower())].add(r['電話']) for r in csv.DictReader(open('data/hk_contacts_backup.csv',encoding='utf-8-sig'))]; print('同名多号组',sum(1 for v in g.values() if len(v)>1))"

# 手动全量复筛备用池（改完规则后建议跑一次）
python -c "import ban_rules,csv;[print(r['公司名稱'],ban_rules.is_mine(r['公司名稱'],r['郵箱'],r['來源鏈接'],r['類別'])) for r in csv.DictReader(open('data/hk_contacts_backup.csv',encoding='utf-8-sig')) if ban_rules.is_mine(r['公司名稱'],r['郵箱'],r['來源鏈接'],r['類別'])]"
```

**加新规则的标准姿势**：往对应排雷脚本（mine_sweep_r12.py 等）顶层加一行 `re.compile(...)` 赋值，AST 收集器自动并入，`hr_screening_check.py` 加上正反用例即可。变量名含 `KEEP/WHITELIST` = 误报保护；含 `CAT_BAN` = 只查类别字段。

## 七、已知既定语义（非缺陷，勿「修复」）

- 白名单词「運輸」会豁免含運輸署的名字（保护货运公司，与原排雷脚本一致）
- 「Bruce Law Stunts」「Adva Optical」「Doctor Web」等误报保护名单见 KEEPS
- JUNK_CHARS（®™·• 等装饰字符）/JUNK_START（欢迎语开头）名单是历史既定删除标准
- 上市公司、连锁店为名单制覆盖，无法穷举（见上表说明）
- 名嵌网址（https://www.、.com、.hk）/名含 8 位电话/名字过短 <2 = R3 质量剔除口径，勿删（上次揪 171 条垃圾行）
