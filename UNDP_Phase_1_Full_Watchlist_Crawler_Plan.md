# UNDP Crawler — 全来源探索、历史回采与框架优化计划

## 1. 目标与边界

本轮在现有 undp-crawler 项目上继续开发，不重新创建爬虫工程。UNDP 内部 Agent 已验证支持上传采集 JSON 的 ZIP 及独立 Skill。先交付可信、可复用的文章数据包，报告 Skill 在下一阶段开发。

- 项目根目录 `/Users/mileshe/Desktop/Yuki-联合国/Agent项目`
- 需求文件 `UNDP_Kyrgyzstan_Daily_Intelligence_Briefing_Task_and_Sources.docx`，以第 2 节完整 watchlist 为准。
- 爬虫目录 `undp-crawler/`
- 目标窗口保持不变，使用 `Asia/Bishkek`，即 2026-12-17 00:00 至 2026-12-18 00:00（不含）。等价 UTC 窗口为 2026-12-16 18:00 至 2026-12-17 18:00（不含）。
- 当前依赖为 `httpx==0.29.0`、`scrapling[fetchers]==0.5.4`。继续使用项目 .venv，新增依赖需有实际收益。
- 全部原规格 Tier 1–4 均进入来源调查表。Telegram 在原规格是可选扩展，本轮也调查指定类别；能合法、可靠回溯的公开渠道才纳入采集。
- 本轮不做翻译、语义事件归并、新闻重要性判断、LLM 写作、RAG、AgentScope 或自动分发。附件解析仅用于补充可核验原文。

以已有 2026-12-17 的 25 条结构化记录、45 份语言正文作为历史基线。已有六家机构有数据，但内阁、国家银行覆盖仍为 partial；数字发展部独立站失败，统一门户返回零条；总统府之前因 robots 规则未采集。不要把旧记录重新称作本轮成功结果。

## 2. 全来源范围

下列 URL 是规格提供的入口或前期已发现的入口，须实测更新，不表示本轮已确认可访问。来源数量按机构和媒体统计，多语言 URL、新闻栏目、独立 RSS 另行记录。

### 2.1 Tier 1 — 政府、议会与央行（8 家）

| 来源 | 优先入口 | 验证重点 |
|---|---|---|
| 总统府 | https://president.kg/ 与 https://president.kg/ru/sobytiya | 允许的官方 RSS/API/授权公开渠道；如继续受限，用其他已授权来源作为补充证据并注明来源 |
| 内阁 | https://www.gov.kg/ru/post/all、https://www.gov.kg/en、https://www.gov.kg/ | RU/KG/EN 独立列表和日期、详情、语言版本关联 |
| 议会 | https://kenesh.kg/ | 保留已验证公开 API，核查新闻、议程及相关立法公告 |
| 财政部 | https://egov.kg/ru/ministry/finance/news、https://minfin.kg/ | 统一门户 API 与独立站覆盖差异 |
| 经济与商务部 | https://egov.kg/ru/ministry/economy/news、https://egov.kg/en/ministry/economy、https://mineconom.gov.kg/ | 保留共用 API，核查栏目、语种及旧域名 |
| 数字发展部 | https://digital.gov.kg/、https://egov.kg/ru/ministry/digital/news | 复查独立站；统一门户零结果不能证明独立站无新闻 |
| 农业部 | https://agro.gov.kg/、https://egov.kg/ru/ministry/agriculture/news | 统一门户、语言及相关附件 |
| 国家银行 | https://www.nbkr.kg/index.jsp?lang=RUS、https://www.nbkr.kg/index.jsp?lang=ENG | 主新闻、金融市场、利率和政策公告，RU/KG/EN，公告及 PDF 发表日期 |

### 2.2 Tier 2 — Donors、IFIs、UN 和合作伙伴

| 来源 | 入口 |
|---|---|
| ADB | https://www.adb.org/where-we-work/kyrgyz-republic |
| World Bank Group | https://www.worldbank.org/ext/en/country/kyrgyzrepublic |
| EBRD | https://www.ebrd.com/home/what-we-do/where-we-invest/kyrgyz-republic.html |
| EU Delegation / EEAS | https://www.eeas.europa.eu/delegations/kyrgyz-republic_en |
| UN in Kyrgyzstan / UNCT | https://kyrgyzstan.un.org/en、https://kyrgyzstan.un.org/ru |
| UNDP Kyrgyzstan | https://www.undp.org/kyrgyzstan |

同时调查规格列出的渠道：Swiss SDC/SECO、Germany BMZ/GIZ、JICA、KOICA、UK FCDO、Norway、USAID、EDB、GCF、IFAD。原文件没有逐个提供 URL，先通过官方网站核实目前的机构身份、国别项目页面、新闻入口及语言，记录真实可用 URL。不要凭空构造域名，也不要假定每个机构仍有活跃的国别门户。

优先查国别新闻、项目公告、融资/拨款/审批新闻及政策声明。对于全球站点，限定 Kyrgyzstan、Kyrgyz Republic 及其俄语、吉语名称，结合国别标签或搜索字段。全球新闻不能因为出现 Central Asia 就全部下载入正式数据集。地理相关性不明确的文章保留待核记录。区分项目详情页更新时间和当日新闻发表时间。

### 2.3 Tier 3 — 14 家媒体

| 媒体 | 规格入口 | 首选调查方式 |
|---|---|---|
| 24.kg | https://24.kg/、https://24.kg/english/ | RU/EN 新闻日期归档、公开 RSS |
| AKIpress | https://akipress.org/、https://kg.akipress.org/ | 日期归档、栏目；部分内容受订阅限制 |
| Tazabek | https://www.tazabek.kg/ | 公开标题、摘要和链接；不获取受限正文 |
| Kabar | https://kabar.kg/、https://ru.kabar.kg/ | RU/KG/EN 归档及官方转载 |
| Economist.kg | https://economist.kg/ | 日期归档、RSS 或 sitemap |
| Akchabar | https://www.akchabar.kg/ | RU/KG 金融新闻归档 |
| Kaktus Media | https://kaktus.media/ | 日期归档、正文 |
| K-News | https://knews.kg/、https://knews.kg/feed | 验证原生 RSS、历史归档 |
| Vesti.kg | https://vesti.kg/、https://vesti.kg/?format=feed&type=rss | 验证原生 RSS、历史归档 |
| Vecherniy Bishkek | https://www.vb.kg/、https://www.vb.kg/?rss | 验证原生 RSS、历史归档 |
| Kloop | https://kloop.kg/、https://kloop.kg/feed | 验证原生 RSS、RU/KG 归档 |
| Azattyk (RFE/RL) | https://www.azattyk.org/、https://www.azattyk.org/api | 验证实际公开接口及语种归档 |
| Eurasianet | https://eurasianet.org/、https://eurasianet.org/rss.xml | RSS、国别搜索及归档 |
| The Diplomat | https://thediplomat.com/ | 国别搜索、站点归档、Google News RSS 补充 |

本阶段采集规格范围内当日可取得的新闻及公告。不要过早做 UNDP 重要性过滤；后续 Skill 决定取舍。对于区域媒体按吉尔吉斯斯坦相关性进行范围限制；对覆盖广泛的本地媒体尽可能保存相关政治、治理、经济、社会、发展合作等栏目，并记录实际栏目、明确排除范围和覆盖依据。

### 2.4 Tier 4 — 5 组 Google News RSS + 公开 Telegram

沿用原规格五组查询的关键词和语言/地区参数：

1. Kyrgyz Government & Cabinet（RU）
2. Key Economic Ministries & National Bank（RU）
3. IFIs & Donors（RU）
4. IFIs, Donors & UN（EN）
5. Kyrgyzstan Politics & Economy（EN）

**本次是历史回采，不能直接沿用 when:1d。** 研究历史日期搜索（例如 after/before 扩大候选窗口）及站点限定查询的实际返回情况，再访问原始发布者页面核对首次发布日期。Google RSS 只能提供候选，搜索结果排序、索引时间和 feed 的 pubDate 不能保证覆盖完整或等同原文发布时间。核查重定向是否能解析到真实发布者 URL。未能回溯的查询标记受限，禁止用今日新闻替代目标日数据。跨渠道发现的同一原始 URL 合并发现记录，Google News 不算独立报道来源。

调查 Telegram 的总统府、内阁、议会、财政部、经济部，以及 24.kg、AKIpress、Economist.kg、Kaktus Media 官方公开频道。由机构官方网站反向确认 @username；只有允许访问的公开频道预览或授权接口才可用，确认实际可回溯 12 月 17 日、消息日期和永久链接。无法验证的列出，不采集私密群、用户数据或绕过限制的内容。

## 3. Phase 1.3A — 全量网站调查

先覆盖全部来源，再分批开发。调查产物必须实测并可复现：

- 为每个机构/媒体建立稳定 source_id，记录 tier、source_type、语种、官方入口、栏目、RSS、sitemap、公开 API、允许的域名及重定向。
- 验证入口 HTTP 状态、响应类型、TLS、robots、是否存在授权/付费限制，区分客户端网络故障与目标站点阻塞。
- 找到目标日期可用的列表、分页、日期筛选、文章详情、原始链接及正文结构。
- 每站尽可能验证至少一条目标日文章的标题、发布日期依据、正文、语言和原文链接；如无文章，检查跨日相邻页面和栏目是否完整后再判定。
- 通过 RSS/XML、sitemap、HTML/JSON-LD、公开搜索或正常浏览器加载请求寻找稳定接口。
- 对动态网页，使用已经安装的 Scrapling 0.5.4 浏览器会话能力记录正常页面加载产生的公开数据请求。逐个验证 API 合法可用性和分页；不记录认证凭据或私密信息。DynamicFetcher 已在 v0.5 移除，先从当前安装源码核对 StealthySession/StealthyFetcher 的实际签名。
- 如遇 robots 禁止、验证码、订阅墙、登录要求或明确访问限制，记录并寻找允许的官方/公开替代渠道；不借浏览器、伪装或代理池规避限制。

交付 `docs/all_sources_access_report.md` 与机器可读的 `config/sources.json`（也可沿用现有 config.py，避免重复配置）。来源表每个入口记录 `access_status`、`collection_method`、`historical_coverage`、`date_evidence`、`content_access`、`sample_urls`、`tested_at`、`limitations` 及下一步。对区分“发现了列表”“拿到完整正文”“历史覆盖已核验”尤其严格。

## 4. Phase 1.3B — 按批次实现目标日采集

| 批次 | 任务及顺序 | 验收 |
|---|---|---|
| B1 Tier 1 | 补数字发展部与总统府，复查其他六家；国家银行政策 PDF、三语栏目，内阁独立语言列表 | 旧 25 条记录有对照；新增、遗漏、差异有依据 |
| B2 Tier 2 | 六个国别入口及所有列出的合作方渠道 | 公开新闻/公告、国别筛选、融资政策类附件 |
| B3 Tier 3 RSS/静态 | 优先有 RSS 的媒体及允许的静态历史归档 | 确认可回溯目标日、逐条原文获取 |
| B4 Tier 3 动态/受限 | 调查分页 API、浏览器渲染、复杂 HTML；付费站公开摘要 | 全文与摘要清楚区分 |
| B5 Tier 4 | 五组历史搜索、公开 Telegram 调查及允许的历史消息 | 与已采集原文去重，保留发现渠道；覆盖受限如实报告 |

优先复用模板：JSON API、RSS/Atom、日期归档/分页、站点地图、静态详情页、动态网页。发现多个来源结构相同时增加可配置的通用采集器。只有特殊模板才单独编写 collector。现有 EgovCollector 和议会公开 API 继续复用。

分页必须检查置顶内容、重复页、跨日期边界、未排序记录与结束条件。对于高流量媒体优先使用日期归档，避免无目的地扫描全站。设置请求上限和停止条件；触发上限时标记 partial。

日期必须区分首次发布日期、更新时间、事件时间、采集时间。来源时区不明时保留原值和假设；仅日期不虚构时分秒；证据冲突或无法判定的进 needs_review，先与确认日期数据隔离。邻近日期仅可出现在 raw 和诊断中。

## 5. Phase 1.4 — 框架与正文提取优化

获得至少一批实际数据、明确失败模式后开展。不要为了提高框架使用比例重写已稳定的 JSON API 采集器。

### 5.1 统一采集基础设施

- HTTPX 保留公开 JSON、RSS/XML 请求和附件下载。对静态 HTML 优先测试 Scrapling FetcherSession 与 Selector。
- 将 HTTPX、FetcherSession、必要浏览器访问与系统 curl 例外纳入同一访问策略。统一来源域名/跳转规则、合理超时、限速/Retry-After、重试、错误分类、TLS 验证；浏览器正常访问同样遵循规则。
- 标准库 XML 或 feedparser 处理 RSS/Atom，测试命名空间、不同日期格式、编码和链接去重；确有必要才添加依赖。
- 对接实际有效的 sitemap/sitemap index；lastmod 仅用于候选发现，不能当首次发布时间。验证当前版本 SitemapSpider 是否适合历史新闻发现。
- 同一站点有多页时测试会话复用，允许来源间低并发，同域受速率约束。默认先低并发，按实测逐步调整。
- 单站失败不影响其它站，失败队列可单独重跑，已成功的原始数据可离线复用。遇到访问规则变化或持久失败，降级到待人工处理。
- 线程/异步状态需按来源隔离，避免共用可变统计、限速竞争及输出文件写入冲突。

### 5.2 用真实 HTML 改善正文、日期及链接提取

建立分级提取：

1. API/结构化数据中有明确正文与发布日期 → 直接使用，保留原始字段和 HTML。
2. 静态文章优先使用已验证的 Scrapling CSS/XPath 定位文章容器及元数据，从每张新闻卡片内部提取标题、网址、日期。
3. 未知模板可测试 JSON-LD、Open Graph、article/main 等标准结构，再将 Trafilatura 作为通用正文抽取候选，与真实样本对照决定是否引入。
4. 页面需要 JavaScript 时，先确认是否存在允许独立调用的公开数据接口；若无，再使用正常浏览器渲染。
5. 标准选择器失效时，测试 Adaptive Scraping、find_similar、find_by_text 等能力寻找候选。新候选需经标题、日期、正文范围及原文校验，无法确认时进入 needs_review，避免静默提错。

特别处理：
- NBKR：以链接节点、相邻日期和正文边界为核心，逐条比对现有正则分段结果；检查政策/利率公告 PDF；保留金融表格行列关系及单位。不要只统计 HTML 链接数量。
- 内阁：逐卡片读取日期和链接，避免多个独立列表 zip 后配对错位。
- 媒体：清除推荐阅读、菜单、广告、社交分享和重复导语；保留标题、小标题、段落、列表、关键表格、数字、单位和语言。
- 多语言版本：使用官方关联 ID/URL 优先；原文和翻译版本不得误删。跨机构报道即使内容类似也保留；事件级语义归并留到后续 Skill。
- 正文为空、只有登录/付费提示、只有标题或摘要时明确 content_status；重要公开 PDF/公告有日期依据时下载原件，若需要正文则提取带页码文本并验证质量；无法解析的扫描件记录限制。

### 5.3 评估 Scrapling Spider 框架是否值得接管调度

当前已具备 runner.py、access.py、CollectionContext、collectors、processing、storage。扩大来源后，在测试分支上选择代表性来源做小型对照：

| 代表样本 | 对照目的 |
|---|---|
| Egov JSON API | 保持正确输出、避免不必要的浏览器调用 |
| 国家银行复杂 HTML | 正文边界及多语言一致性 |
| 一个 RSS 媒体 | 订阅与归档协调、URL 去重 |
| 一个分页或动态媒体 | 请求队列、会话和失败恢复 |
| 一个 IFI 国别门户 | 多栏目与历史范围 |

比较当前 runner 与 Scrapling Spider 的请求调度、分页/队列、去重、暂停恢复、失败隔离、日志与统计，在真实权限和速率限制下测量文章发现数、漏采/误入、正文完整性、请求数、运行耗时、失败恢复效果和维护成本。

优先采用测试证明有收益的框架能力。若 Spider 能显著减少调度代码并保持兼容，则逐步迁移适合的 HTML/RSS 采集任务，保留 HTTPX API 适配器。若收益不足，保留轻量 runner，整合 FetcherSession、Selector 等已经证明有效的模块。无需同时引入 Scrapy、Crawlee、Crawl4AI。

## 6. Phase 1.5 — 数据验证与 UNDP Agent 上传包

### 6.1 统一文章 JSON

兼容现有 article_id/source_id/institution/source_url/language_urls/published_at_raw/published_at/date_evidence/content/title/attachments/validation_status 等字段，新增必要字段：
- tier、source_type（government、ifi、un、donor、media、telegram）、publisher、discovered_via（API/RSS/搜索/官网等）
- canonical_url、content_status（full_text/snippet_only/headline_only/unavailable）、collection_method、extraction_method
- date_precision、timezone_assumption、first_publication_verified/日期不确定性、updated_at、fetched_at
- raw_file/raw_files、content_hash、附件原始链接及文本页码（如有）
- 可选稳定段落定位（如 P001），保留原文、原始语种、自然段落和表格；不生成模型总结。

去重以发布者文章 ID、规范 URL、语言版本关系和正文哈希辅助判断。跨渠道发现同一发布者原文，合并发现记录；不同独立发布者保留证据。对 source_type 和转载来源作清楚区分，媒体报道不能冒充政府官方声明。

### 6.2 本地完整档案 + 轻量上传 ZIP

保留现有基线目录，先使用新输出目录进行本轮采集、验证和优化，确认后再整理正式产物。建议：

```text
data/2026-12-17-full/
  raw/
  articles/
  attachments/
  manifest.csv
  summary.json
  needs_review.csv
  run.log
  source_coverage.json
exports/
  undp_articles_2026-12-17.zip
```

ZIP 内只保存 Agent 下一阶段实际需要的材料：

```text
manifest.json       # 日期、时区、来源范围、版本、记录数、文件索引
source_coverage.json # 每个来源/栏目/语种的采集状态与缺口
articles/*.json     # 原文、多语言、链接、日期证据、内容访问状态
needs_review.json   # 有不确定性的记录，独立于确认日期的文章
README.md           # 目录、字段说明、证据边界
```

如可用的 PDF 文本对事实核查必要，可增加 attachments_text/ 的带页码文本及原文链接。原始 HTML、重复原始响应、二进制附件及日志留在本地完整档案，需要再单独导出。ZIP 不得包含 .venv、缓存、Cookie、Authorization、API key 或其他敏感信息。对 ZIP 内每个 JSON、相对路径、UTF-8、文件数和清单一致性进行自动验证，记录大小和 SHA-256。内部 Agent 已支持上传，但实际文件大小限制、解压及识别能力仍以真实测试为准，不预设限制。

### 6.3 验收标准

- 完整 watchlist 每个来源和查询均有调查结果，区分入口、栏目和语种，不用单一数字伪造成功率。
- 对来源状态明确区分 complete、partial、confirmed_empty、restricted、unreachable、parse_failed、date_unverified；零条文章只有确认查完相关历史列表后才能标记 confirmed_empty。
- 对所有入正式集的文章校验目标发布日期；不确定记录进入复核区。来源发布日期、日期精度与依据保留。
- 目标是有效记录具有原文链接、来源身份、日期依据和内容状态；能取得全文时要验证全文完整性。公开摘要路径单独统计，不谎称抓到全文。
- 每站尽可能人工抽查 1–3 篇；数量较少的站点全查。核对归档边界、分页及同一事件多语言版本。没有独立对照时明确无法测量真实召回率。
- 将原有 25 条文章用 raw 数据离线回放，保留原有 16 项测试并扩展：日期边界、RSS 格式、重复页、选择器失效、正文缺失、付费提示、多语种、JSON/CSV 一致性、故障恢复、ZIP 校验。
- 优化前后使用同一份原始样本比较标题、日期、正文、附件、语言、记录 ID；增加或减少的结果有原因和依据。
- 输出可上传、可解压的 ZIP 及质量/覆盖报告，并提供单站、按 tier、全量、失败来源重跑、离线回放和导出命令。未验证的来源清楚列明。目标日仍是 2026-12-17；连续七日验证可在后续生产稳定性测试进行，不是本轮的采集目标。

## 7. 建议代码演进

扩展当前模块，避免新建平行工程。

```text
undp-crawler/
  main.py
  config.py 或 config/sources.json
  access.py
  runner.py
  models.py
  discovery/       # 网站探测、公开接口和历史入口调查
  collectors/      # egov、parliament、nbkr、cabinet、president + 通用 RSS/HTML/API
  processing/      # 日期、正文、文章标准化
  storage/         # 原始响应、附件、清单
  scripts/         # 离线验证、ZIP 导出
  tests/
  docs/
  data/
  exports/
```

可按实际复杂度调整。main.py 继续只提供命令行入口。尽量通过来源配置复用规则；特殊网站单独适配。保留原始项目和旧输出，不为了目录形式生成空模块。

## 8. 给 Codex 的执行要求

先阅读原始规格、现有代码、环境文档、测试、25 条数据与 Scrapling 技术评估，然后按 Phase 1.3A → 1.3B → 1.4 → 1.5 执行。先完成全来源调查和可用路线验证，再编写采集适配和正式目标日下载，之后用实际样本进行框架能力优化与回归测试。

分阶段提交清晰的证据、代码改动、实测数据、未完成来源及阻塞。某个站受限时继续其他来源；不要跨权限绕过限制、不要虚构请求或文章数量。保留原有有效数据。完成后汇报：

1. 完整来源登记表与实际覆盖差异。
2. 按 Tier、来源及内容状态的文章数量及限制。
3. 新增和修改的模块、代码优化前后对比。
4. Scrapling 框架能力的实际使用范围及 Spider 选型理由。
5. 测试结果与保留的风险。
6. 最终 JSON ZIP 的绝对路径、记录数、大小、校验结果。

本阶段完成后，再用同一份 ZIP 设计 UNDP 日报 Skill，按用户已验证的内部 Agent 上传方式交付。

