# 香港中小企业公开联系方式采集工具

按那单兼职的要求做的：收香港中小企业固话/手机/邮箱，排除黄页/金融/秘书公司/学校/政府/上市公司，电话必需、邮箱可选，同公司多号或多分店只算 1 条。

## 环境

Windows，Python 3.9+。一键跑（自动建 venv、装依赖）：

```
双击 run.bat
```

或者命令行：

```
cd /d <HK_TOOLKIT_DIR>
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py demo
```

## 命令

| 命令 | 作用 |
| --- | --- |
| `python main.py demo` | 用内置样例跑通全流程，看结果对不对 |
| `python main.py all` | 按 config.yaml 抓取 + 清洗 + 导出 |
| `python main.py crawl` | 只抓取，结果落中间文件 |
| `python main.py clean` | 不重新抓，只对已有中间数据去重导出 |
| `python main.py all --config 别的.yaml` | 用别的配置 |

退出码：0 全部成功 / 1 跑完但没有有效数据 / 2 异常失败。

## 目录

- `config.yaml` — 所有可变参数（数据源、选择器、限速、重试、过滤词、输出路径）
- `main.py` — CLI 入口
- `hk_contacts/` — 核心代码（抽取、HK 号码校验、去重、存储、爬虫、导出）
- `sample_input.html` — demo 样例
- `data/` — 运行后生成：原始 HTML / extracted.jsonl / state.json / hk_contacts.csv / hk_contacts.xlsx / run.log

## 怎么接真实数据源

只改 `config.yaml` 的 `sources:`，不用动代码。三种类型：

1. `local_html` — 已经另存到本地的页面，填 `path` 和 CSS 选择器。
2. `html_list` — 普通列表站，填 `start_urls`（或 `pagination.url_template` + 页数）和选择器。
3. `playwright` — JS 渲染页（Google Maps 这类），需额外 `pip install playwright` 且 `playwright install chromium`。

选择器的 `card` 指一条记录的容器，`company` / `phone` / `email` 指容器内字段。选择器抓不到时会自动对整个卡片文本做正则兜底（8 位 HK 号码 + 邮箱）。

新增来源照着现有段落复制一份，`enabled: true` 即可。

## 工程细节

- 请求超时 20s、失败重试 3 次（指数退避）、每次请求间隔 2s+随机抖动
- 断点续传：已处理的 URL/文件记在 `data/state.json`，重跑自动跳过
- 中间结果 `extracted.jsonl`，写文件走临时文件 + 原子替换，中断不留半个文件
- 分级日志输出到控制台和 `data/run.log`
- 全部参数外置在 config.yaml，没有散落的硬编码

## 说实话的部分（经济账）

- 瓶颈不是爬虫，是数据源。香港 Companies Registry 要钱且没电话；真正能稳定出号码的是 Google Maps 商家页、公司官网 contact 页、行业商会名录这类公开页面。Google Maps 要上 Playwright，慢且容易触发风控。
- 0.01 元/条（100 元/万条）这个价，纯手工找肯定亏，必须靠自动化 + 批量才划得来。按这个工具的配置，2s 间隔意味着单线程一天大概 4 万次请求上限，实际有效数据远低于这个数——因为很多页面没号码、还要去重。要不要上多并发，看你单价能不能谈上去。
- 交付前记得抽查 CSV：号码格式统一是 `+852 XXXX XXXX`，同一公司只留一条（手机号优先于固话）。

## D 盘 SQLite 数据库（长期合作扩展）

- 库文件：`<DB_DIR>\hk_contacts.db`（SQLite 单文件，免费零部署）
- 表：`backup_pool`（备用池，每日自动增量灌入）/ `main_10000`（主表快照，只读对照）/ `sync_log`（同步记录）
- 索引：`phone8`（电话尾8位）、`namekey`（公司名键）、`category`，随手查询都走索引
- 每日凌晨任务（daily_grow_backup.py）采集完自动调用 db_sync.py 灌库，幂等不重不漏；`--no-db` 可跳过
- 手动同步：`python db_sync.py --stats`（CSV 是唯一源头，改了 CSV 重跑即可修正库）

查询示例（`python -c` 或任意 SQLite 客户端连 `<DB_DIR>\hk_contacts.db`）：

```sql
-- 按电话查是否已在主表
SELECT * FROM main_10000 WHERE phone8='91234567';
-- 备用池按类别取 100 条带邮箱的
SELECT company, phone, email, link FROM backup_pool
WHERE email != '' AND category='贸易' LIMIT 100;
```

## 多源架构（2026-11-20 扩源）

每日任务现在是多源管道：HotFrog（主力）+ OpenStreetMap（源 2）+ Europages（备用探针，默认关）。

| 源 | 采集器 | 断点 | 反爬 | 现状 |
|---|---|---|---|---|
| HotFrog HK | harvest_hotfrog.py | sitemap URL done 集 | ALTCHA 自动破解 + Chrome TLS | 55,312 URL，剩 ~10,500 待采，每日任务自动消化 |
| OpenStreetMap | harvest_osm.py | 96 格网格 state | 直连零反爬（免费开放数据） | 全网格首次采集，带电话 POI 预计数千条 |
| Europages | harvest_europages.py | 分页 state | 需 mihomo --proxy | 香港产出≈0（仅付费 featured 有电话且多为外国公司），`--with-ep` 显式启用 |

已探明不可用的源（别再浪费时间）：Kompass(WAF 405)、EC21(403 硬拦)、TradeKey(联系方式打码)、88DB/Cylex/yellow.place(死站/停放)、Yelp(404+敌意)、商三大会名录(404/无名单)、data.gov.hk 新数据集(已吃饱：7 个数据集 30,687 条在手)。HR 禁项香港黄页/OpenRice 永不触碰。

新源灌入走 `state_ingest.json` 幂等状态（只有入库成功的 key 记 seen，禁雷/无效的保留可重筛）；OSM 每晚全网格重扫能吃到新增 POI。OSM 源头就剔连锁品牌（惠康/KFC/汇丰等 HR 禁项）。

## 每日限额（2026-11-20）

备用池**不设上限**；每次运行新增上限 `--max-add`（默认 10000 条，跨 HotFrog/OSM/EP 全部源合计），额度用尽时剩余记录留待下次运行（state.HF 持久化断点，不丢数据）。手动全速灌入：`python daily_grow_backup.py --max-add 0`。

## HR 初筛机制（2026-11-20 固化）

- **规则依据**：`HR初筛对照表.md`（HR 要求原文 → 机制映射 → 自检用例 → 维护指南，HR 改要求先改这里）
- **禁源 18 站**：HR 官方清单焊进 `ban_rules.SOURCE_BAN_DOMAINS`，来源链接域名命中即整条判雷（高于误报保护）
- **自检**：`hr_screening_check.py`（56 用例：每条禁项正例必须拦 + 已知误报必须放行 + 去重基线验证）。每日任务**起飞前自动跑 --fast 版**，回归不过就中止入库；改规则后手动跑完整版
- 已修复盲区：繁体「醫院/診所/藥房」系列无人管（R7 只收了简体）→ EXTRA_TRAD_MED；slug 词 `parking`

## 循环流水架构（2026-11-20 重构, HR 定稿口径）

每日任务现在是**闭环流水**：`采集一批 → 筛选和清洗 → 批次入库 → 不足目标条数就回头再采 → … → 多轮终审 → 达标且条件符合 → 写入 D 盘数据库`。

- **目标条数**：`--max-add`（默认 10000，跨源合计），是"凑满为止"的目标而非一次性截断；`0=不限（采尽所有源）`
- **每轮批量**：`--batch-urls`（默认 500 个 HotFrog URL）+ `--osm-cells-round`（默认 2 格 OSM）；HotFrog 采尽自动转 OSM；最多 `--max-rounds`（默认 30）轮
- **终审三轮**（R1 禁雷复筛 / R2 查重复核 / R3 数据质量）：不合格条目从备用池剔除并记入 `state.REJECT`（不再重试）；三轮全过才算达标
- **写库门禁**：终审完成后才调 `db_sync.py --prune` 同步 D 盘库
- **断点**：`state_ingest.json`（HF 已入库 URL / OSM 已入库 key / EP / REJECT），限额截断与中断续跑都不丢数据
- **关键修复**：harvest_hotfrog 对无电话页面也落占位记录（`nop:1`）——否则 done 集不含它们，每次运行重复抓且"源采尽"判定永远失灵
