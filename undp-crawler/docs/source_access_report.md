# Tier 1 访问调查

第一轮逐 URL 实测见 probe.txt。200 只说明响应成功。未列出的 RSS、接口、语种内容一致性、翻页、详情正文、日期和目标日回溯均尚未验证。未发现 RSS 声明不能排除独立订阅地址。

|机构|实际验证或阻塞|结构判断及待验项|
|---|---|---|
|经济部|门户 robots 307，旧站 TLS 超时|用户提供的 POST 样本待独立验证|
|财政部|门户同上，独立站证书链失败|共用 API 待验|
|数字部|门户同上，独立站 robots 502|共用 API 待验|
|农业部|门户同上，独立站 robots 301|共用 API 待验|
|国家银行|俄英首页和俄语主新闻均 200，原地址，无 RSS 声明|列表很大，可能内含正文|
|内阁|俄英及根入口均在 robots TLS 校验失败|无法访问|
|议会|根及俄语新闻 200，原地址，各 8 链接，无 RSS 声明|推测 JS 外壳|
|总统府|robots 禁止本客户端访问两个入口|不继续请求|

复查发现门户跳至 /kg/robots.txt，农业站跳至门户农业首页，两者均为 HTML 200，未见有效规则。国家银行主新闻实测含 17.12.2026 和永久链接 material=135604，列表内有 HTML 正文。议会 robots 明确开放 /api。

## 接口和栏目复测

四部委均实测 POST /api/v1/news/search?ministry=机构代码，零基页、每页 8 条，content 内 title 和 HTML content 按 Kg/Ru/En 分列。前三页按 publishedAt 降序，检查 pinned。无偏移，未证明首次上线时刻。文章链接按用户所给模式构造，未逐条验证。独立域名的失败与门户结果分开判断。

银行俄英吉三语分别取 all_news.jsp 的 news-main 与 news-fin，按日期、永久链接 material 和嵌套 HTML 分段，检查整份列表。主新闻和金融市场当日 ID 无交集。index1.jsp 的 item=2546 为利率决议 PDF，俄语最新可见 30.11.2026，item=141 为历史文件列表，两者未确认有当日新增或与新闻重复。公告正文日期不能替代列表日期。

议会用已装 Playwright 和 Chrome 正常加载俄语页面，观察到 GET /api/posts，category=1，page 从 0 起，每页 9 条。第一页有 pinned=true，故须排除置顶对普通顺序的干扰。

浏览器点击议会新闻后实测 /ru/posts/{id} 对应 /api/posts/{id}，contentKg、contentRu 是 HTML，publishDate 与 createdAt、updatedAt 独立。总统府 robots 明确对 * 禁止 /，未请求受限新闻页。

## 内阁复测更新

HTTPX 证书链失败后，macOS /usr/bin/curl 在正常 TLS 验证下成功读取 robots 和 /ru/post/all。新闻允许访问。列表通过 ?page=2 翻页，按 .section-item__date_* 筛选，详情使用 article:published_timed（含 +06:00）和 .news-inner-content。26871、26872、26873 均取得俄吉正文。未发现可独立保留的英语正文。尚未单独遍历英语和吉语索引。入库前去除含 token 的 meta 和 input。总统府仍受限。

## Phase 1.2 环境复核

以上浏览器操作记录属于 Phase 1.1 的接口调查。正式采集议会新闻使用 HTTPX。Scrapling 0.5 起移除了 DynamicFetcher，0.5.4 使用 StealthyFetcher。环境测试只加载本机临时动态页面，详见[依赖核查](environment.md)。
