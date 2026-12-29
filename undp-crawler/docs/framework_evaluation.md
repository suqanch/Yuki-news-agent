# Scrapling 0.5.4 对照验证

真实归档选取 Egov JSON、央行复杂 HTML、K-News RSS、Kabar 日期归档和 UNCT 国别新闻列表各一份。通过本地 HTTP 服务提供相同响应，加入重复请求和一个 404。HTTPX、Scrapling FetcherSession 与 Spider 均请求 6 次，5 份响应的 SHA-256 完全相同。一次试验分别为 28.76、31.44、130.14 毫秒。时长仅反映本机单次回放，真实站点延迟和断点恢复性能仍待验证。具体请求明细见 framework_replay.json。

正式流程保留现有 runner。HTTPX 继续负责已验证的公开 JSON，同时在新来源复用同一客户端读取 RSS、XML 和 HTML。Scrapling Selector 负责逐张内阁卡片、媒体正文和结构化发布日期的提取。Kabar 使用官网的按日分页，Economist.kg 读取 archive 的时间标签和下一页，站点地图 lastmod 仅用于候选发现。Scrapling Spider 在回放中能处理重复调度和单个 404，进一步迁移需要适配既有的来源状态、语言关系、访问策略和离线档案。

国家银行政策档案可定位 PDF 和部分标题日期。原复杂正文继续使用历史验证过的正则边界，DOM 定位质量有待逐条验证。自动自适应回填暂未启用，模板失效会显式表现为缺少详情字段。Trafilatura、独立 Playwright 和新依赖均未加入。
