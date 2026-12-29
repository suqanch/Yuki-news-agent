# 吉尔吉斯斯坦 Tier 1 新闻采集 POC

[English](README.md)

## 运行

在项目根目录使用现有 uv 虚拟环境。HTTP 代理通过环境变量传入，TLS 校验保持开启。

```sh
source .venv/bin/activate
export https_proxy=http://127.0.0.1:7897 http_proxy=http://127.0.0.1:7897
python main.py --probe
python main.py --date 2026-12-17 --source economy
python main.py --date 2026-12-17 --source nbkr
python main.py --date 2026-12-17
```

探测只打印结果。省略 --source 时依次执行八个来源。

## 调用流程

1. main.py 解析参数，调用 access.probe 或 runner.run_crawler。
2. config.py 定义机构、入口、语言、时区、超时和重试。access.py 处理网络、robots、重定向和限速。runner.py 为每次任务创建 Access，为每个来源分别创建 models.CollectionContext，run_source 隔离来源异常。
3. collectors/ 下的 egov.py 为 economy、finance、digital、agriculture 共用 HTTPX 门户接口。parliament.py 通过 HTTPX 读取列表和详情。nbkr.py 用 Scrapling Fetcher 获取静态页面。cabinet.py 使用 macOS 系统 curl 证书链和 Scrapling 解析。president.py 仅检查访问许可。
4. 采集器生成 models.ArticleInput。processing/text.py 清洗 HTML，dates.py 处理时间，article.py 验证、合并语言并按来源与 ID 去重。
5. storage/files.py 保存响应和 JSON，attachments.py 管理附件与重复下载校验，reports.py 输出清单、复核队列、统计与日志。调查记录见 [docs/source_access_report.md](docs/source_access_report.md)。

## 测试

```sh
python -m unittest discover -s tests -v
python test-env.py
python test-env.py --browser
```

单元测试使用模拟请求和临时目录。tests/test_replay.py 只读 data/2026-12-17，用原始响应连续回放两遍，对比清单和文章业务字段，排除下载时间与原始文件路径。缺少历史样本时跳过对应测试。内阁英语页面未归档，测试模拟该请求缺失。总统府无文章可回放。历史样本没有政策附件，附件复用用模拟响应验证。

Scrapling 固定为 0.5.4。0.5 起移除了 DynamicFetcher，浏览器采集使用 StealthyFetcher。test-env.py 默认只验证导入，加 --browser 才启动已安装的 Chrome 并加载本机临时页面。正式采集无需浏览器。详见[环境核查](docs/environment.md)。

## 新增来源

在 config.py 登记机构和入口。共用门户的部门加入 MINISTRIES 后复用 EgovCollector。其他站点在 collectors 下实现 collect(ctx)，通过 ctx.access 获取响应，调用 save_raw_response 存档并将 ArticleInput 交给 process_article。将采集函数登记在 runner.run_source，核对 models 中的 collection_method，补上分页、日期和失败测试。先确认访问许可，再验证真实页面。
## 复核方法

按 Asia/Bishkek 自然日筛选，精确到日期的字段不补零点。无时区的发布时间按当地时间假设，首次发布属性未经独立证实。正文中的事件日期不参与筛选。API 新闻与独立网站并未证明同步，结果限实际访问的栏目。门户检查连续两个整页早于目标日及跨页顺序，议会置顶另算。此策略不能保证后面无异常补录。

data/日期 下 summary.json 为各机构最后一次尝试，manifest.csv 为历次成功留存的并集。失败重跑仍可见旧记录，勿将两种计数相加。articles_discovered 是列表扫描量，含其他日期。articles_in_date_range 是正文有效的目标日记录次数，articles_downloaded 按机构和 ID 去重。languages 按有正文统计。raw 保存跨日分页和详情，articles 的 raw_files 可定位原件。银行无明确标题则留空。不同 ID 不凭标题合并。附件仅自动识别带文档扩展名的公开链接，缺少直链的元数据需复核。下载不解析正文。失败和栏目缺口查 errors，日期或正文不明查 needs_review.csv。不要并行启动多个写入同一天的进程。

## 全来源历史回采

建议从项目根目录运行，继续使用现有 `.venv/bin/python`。全来源默认使用 `data/<date>-full`。原有政府采集命令及历史目录仍可按原方式使用。

```sh
.venv/bin/python -B -m discovery.survey --date 2026-12-17 --output /tmp/undp-survey
.venv/bin/python -B -m discovery.spotcheck --date 2026-12-17 --survey /tmp/undp-survey
.venv/bin/python -B main.py --date 2026-12-17 --watchlist
.venv/bin/python -B main.py --date 2026-12-17 --watchlist --source kabar
.venv/bin/python -B main.py --date 2026-12-17 --tier 3
.venv/bin/python -B main.py --date 2026-12-17 --watchlist --failed
.venv/bin/python -B main.py --date 2026-12-17 --replay-baseline
.venv/bin/python -B main.py --date 2026-12-17 --replay --tier 3
.venv/bin/python -B main.py --date 2026-12-17 --export exports/undp_articles_2026-12-17.zip
.venv/bin/python -B main.py --validate-zip exports/undp_articles_2026-12-17.zip
```

使用 `--survey-file /tmp/undp-survey/routes.json` 可传入本次调查。省略时读取交付时的调查证据。调查抓取的页面用于本机分析，URL 明细由报告引用。调查恢复参数 `--resume` 限同一日期及输出目录。清单由磁盘上的成功记录汇总，`last_attempt_new_records` 显示最近一次采集或回放写入的记录数。

- `discovery/sources.json` 登记项目规格内的机构、媒体、查询和 Telegram 发布者。各来源的实测状态、公开入口及范围见 [全来源调查](docs/all_sources_access_report.md)。
- `collectors/publisher.py` 读取已验证 RSS、按日归档、日期分页、站点地图或国别列表，回查发布正文和日期。候选无法通过时间、语言或标题核验时进入 `needs_review`。
- `full.py` 按 Tier 和来源分发已接入的采集器，汇总未接入来源的调查状态。部分公开站点仍须实现日期归档或核实权限。失败重跑只能重新尝试已经接入的路径。
- `storage/export.py` 创建轻量上传 ZIP，检查每篇文章的日期、来源、文件路径、正文状态及 SHA-256。原始响应和附件路径对应本地完整档案。
- 选择器、RSS、XML 和出包测试可离线运行。站点覆盖以实际上一次调查及采集证据为准。

相关附件下载仅限已验证的公开直链，未解析出可读 PDF 文本时上传包省略该文件。新闻记录按发布者和规范 URL 去重。未建立官方对应关系的语言版本保留独立记录。
