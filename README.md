# 数据采集清洗工具

Python 3.9+，Windows 环境。

## 安装

双击 `run.bat` 自动建虚拟环境并装依赖；或手动：

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## 运行

| 命令 | 说明 |
| --- | --- |
| `python main.py demo` | 用样例数据跑通流程 |
| `python main.py all` | 按 `config.yaml` 采集并清洗导出 |
| `python main.py crawl` | 只采集，结果落中间文件 |
| `python main.py clean` | 不采集，只处理已有中间数据 |
| `python main.py all --config other.yaml` | 指定其他配置 |

退出码：0 成功 / 1 无有效数据 / 2 异常失败。

## 配置

所有参数在 `config.yaml`：数据源、选择器、限速、重试、过滤词、输出路径。

数据源类型：

1. `local_html` — 本地 HTML，填 `path` + 选择器
2. `html_list` — 列表站，填 `start_urls` + 选择器
3. `playwright` — JS 渲染页，需 `pip install playwright` 且 `playwright install chromium`

`card` 为单条记录容器，`company` / `phone` / `email` 为容器内字段选择器；抓不到时自动对卡片文本做正则兜底。新增来源复制现有段落，设 `enabled: true` 即可。

## 目录

- `config.yaml` / `config.demo.yaml` / `config.trial.yaml` — 配置
- `main.py` — 命令行入口
- 核心代码包 — 抽取 / 校验 / 去重 / 存储 / 采集 / 导出
- `sample_input.html` — 样例输入
- `data/` — 运行后生成：raw / extracted.jsonl / state.json / 导出文件 / run.log

## 工程行为

- 请求超时 20s、失败重试 3 次（指数退避）、请求间隔 2s+随机抖动
- 断点续传：已处理 URL 记入状态文件，重跑自动跳过
- 中间结果写临时文件后原子替换，中断不留半个文件
- 控制台与文件双路日志
- 全部参数外置在配置里
