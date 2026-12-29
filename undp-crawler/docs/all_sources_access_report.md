# UNDP 全来源访问与历史覆盖

目标日为 2026-12-17，按 Asia/Bishkek 计算。调查结果记录实际访问的 URL、访问时间、状态、日期证据和范围。

来源状态及按语言和正文状态计数见本地 source_coverage.json。入口详情和复测请求同时保存在 all_sources_access.json。

## Tier 1

| 来源 | 历史覆盖状态 | 数据包记录数 | 入口或候选证据 | 缺口 |
| --- | --- | ---: | --- | --- |
| Ministry of Economy and Commerce (economy) | partial | 3 | unreachable × 3，httpx | Egov API only. Robots URL returned HTML with no parsed rule under the prior Access behavior. |
| Ministry of Finance (finance) | partial | 1 | unreachable × 2，httpx | Egov API only. Robots URL returned HTML with no parsed rule under the prior Access behavior. |
| Ministry of Digital Development and Innovative Technologies (digital) | unreachable | 0 | unreachable × 3，httpx | portal empty for date; independent website unavailable during probe；Egov API only. Robots URL returned HTML with no parsed rule under the prior Access behavior. |
| Ministry of Water Resources, Agriculture and Processing Industry (agriculture) | partial | 4 | unreachable × 2，httpx | Egov API only. Robots URL returned HTML with no parsed rule under the prior Access behavior. |
| National Bank of the Kyrgyz Republic (nbkr) | partial | 9 | 200 × 15，httpx | release archives require manual date verification；327 policy-rate PDF links across three languages; no label matched 17.12.2026. Label date semantics still unverified. |
| Cabinet of Ministers (cabinet) | partial | 3 | unreachable × 6，httpx | Three pages each from Russian, Kyrgyz and English indexes. Target-day Russian and Kyrgyz IDs matched; no target-day English index entry observed. |
| Parliament (Jogorku Kenesh) (parliament) | partial | 5 | 200 × 4，httpx / httpx_json | Coverage restricted to traversed lists and available languages |
| President of the Kyrgyz Republic (president) | restricted | 0 | restricted × 2，httpx | robots disallow |

## Tier 2

| 来源 | 历史覆盖状态 | 数据包记录数 | 入口或候选证据 | 缺口 |
| --- | --- | ---: | --- | --- |
| Asian Development Bank (adb) | restricted | 0 | unreachable × 1，httpx | Access investigation only. Date coverage has not been verified. |
| World Bank Group (world_bank) | date_unverified | 0 | 200 × 2，httpx | Access investigation only. Date coverage has not been verified. |
| EBRD (ebrd) | date_unverified | 0 | 200 × 1，httpx | Access investigation only. Date coverage has not been verified. |
| Eurasian Development Bank (edb) | unreachable | 0 | unreachable × 1，httpx | Access investigation only. Date coverage has not been verified. |
| Green Climate Fund (gcf) | date_unverified | 0 | 200 × 1，httpx | Access investigation only. Date coverage has not been verified. |
| IFAD (ifad) | restricted | 0 | 403 × 1，httpx | Access investigation only. Date coverage has not been verified. |
| United Nations in the Kyrgyz Republic (unct) | date_unverified | 0 | 200 × 6，httpx，0 个详情候选 | Country landing/listing only, independent date coverage unverified |
| UNDP Kyrgyzstan (undp) | partial | 0 | 200 × 1, 404 × 1，httpx，9 个详情候选 | Country landing/listing only, independent date coverage unverified |
| EU Delegation / EEAS (eeas) | date_unverified | 0 | 200 × 1，httpx | Access investigation only. Date coverage has not been verified. |
| Swiss SDC / SECO (swiss) | date_unverified | 0 | 200 × 2，httpx | Access investigation only. Date coverage has not been verified. |
| Germany BMZ / GIZ (germany) | date_unverified | 0 | 200 × 3，httpx / rss_atom | Access investigation only. Date coverage has not been verified. |
| JICA (jica) | date_unverified | 0 | 200 × 1，httpx | Access investigation only. Date coverage has not been verified. |
| KOICA (koica) | date_unverified | 0 | 200 × 1，httpx | Access investigation only. Date coverage has not been verified. |
| UK FCDO (uk) | date_unverified | 0 | 200 × 2，httpx | Access investigation only. Date coverage has not been verified. |
| Norway (norway) | date_unverified | 0 | 200 × 1，httpx | Access investigation only. Date coverage has not been verified. |
| USAID (usaid) | restricted | 0 | unreachable × 2，httpx | Access investigation only. Date coverage has not been verified. |

## Tier 3

| 来源 | 历史覆盖状态 | 数据包记录数 | 入口或候选证据 | 缺口 |
| --- | --- | ---: | --- | --- |
| 24.kg (news24) | partial | 173 | 200 × 4，httpx，173 个详情候选 | Sitemap lastmod is a candidate filter and can miss changed or unindexed articles |
| AKIpress (akipress) | date_unverified | 0 | 200 × 3，httpx / rss_atom | Access investigation only. Date coverage has not been verified. |
| Tazabek (tazabek) | date_unverified | 0 | 200 × 2，httpx / rss_atom | Access investigation only. Date coverage has not been verified. |
| Kabar (kabar) | partial | 260 | 200 × 7，httpx / rss_atom，261 个详情候选 | Three dated language archives checked. Cross-language versions with independent URLs kept separately. |
| Economist.kg (economist) | partial | 56 | 200 × 5，httpx / rss_atom，56 个详情候选 | Russian archive only |
| Akchabar (akchabar) | date_unverified | 0 | 200 × 3，httpx | Access investigation only. Date coverage has not been verified. |
| Kaktus Media (kaktus) | restricted | 0 | restricted × 1，httpx | Access investigation only. Date coverage has not been verified. |
| K-News (knews) | partial | 14 | 200 × 2，httpx / rss_atom，16 个详情候选 | RSS retention and scope require independent archive verification |
| Vesti.kg (vesti) | partial | 3 | 200 × 4，httpx / rss_atom，3 个详情候选 | Sitemap lastmod is a candidate filter and can miss changed or unindexed articles |
| Vecherniy Bishkek (vb) | date_unverified | 0 | 200 × 2，httpx / rss_atom | Access investigation only. Date coverage has not been verified. |
| Kloop (kloop) | restricted | 0 | restricted × 2，httpx | Access investigation only. Date coverage has not been verified. |
| Azattyk (azattyk) | date_unverified | 0 | 200 × 4，httpx / rss_atom | Access investigation only. Date coverage has not been verified. |
| Eurasianet (eurasianet) | restricted | 0 | 403 × 2，httpx | Access investigation only. Date coverage has not been verified. |
| The Diplomat (diplomat) | date_unverified | 0 | 200 × 1，httpx | Access investigation only. Date coverage has not been verified. |

## Tier 4

| 来源 | 历史覆盖状态 | 数据包记录数 | 入口或候选证据 | 缺口 |
| --- | --- | ---: | --- | --- |
| Google News discovery (google_government) | restricted | 0 | restricted × 1，httpx | Access investigation only. Date coverage has not been verified. |
| Google News discovery (google_economics) | restricted | 0 | restricted × 1，httpx | Access investigation only. Date coverage has not been verified. |
| Google News discovery (google_donors_ru) | restricted | 0 | restricted × 1，httpx | Access investigation only. Date coverage has not been verified. |
| Google News discovery (google_donors_en) | restricted | 0 | restricted × 1，httpx | Access investigation only. Date coverage has not been verified. |
| Google News discovery (google_politics_en) | restricted | 0 | restricted × 1，httpx | Access investigation only. Date coverage has not been verified. |
| President of the Kyrgyz Republic (telegram_president) | date_unverified | 0 | 尚无已确认的 URL | Access investigation only. Date coverage has not been verified.；No channel confirmed from accessible publisher pages；No channel handle found on successfully fetched publisher pages |
| Cabinet of Ministers (telegram_cabinet) | date_unverified | 0 | 尚无已确认的 URL | Access investigation only. Date coverage has not been verified.；No channel confirmed from accessible publisher pages；No channel handle found on successfully fetched publisher pages |
| Parliament (Jogorku Kenesh) (telegram_parliament) | date_unverified | 0 | 尚无已确认的 URL | Access investigation only. Date coverage has not been verified.；No channel confirmed from accessible publisher pages；No channel handle found on successfully fetched publisher pages |
| Ministry of Finance (telegram_finance) | date_unverified | 0 | 尚无已确认的 URL | Access investigation only. Date coverage has not been verified.；No channel confirmed from accessible publisher pages；No channel handle found on successfully fetched publisher pages |
| Ministry of Economy and Commerce (telegram_economy) | date_unverified | 0 | 尚无已确认的 URL | Access investigation only. Date coverage has not been verified.；No channel confirmed from accessible publisher pages；No channel handle found on successfully fetched publisher pages |
| 24.kg (telegram_news24) | partial | 0 | 200 × 1，httpx，27 条目标日公开消息链接 | Access investigation only. Date coverage has not been verified.；Public messages observed. Publisher article identity not verified for these links. |
| AKIpress (telegram_akipress) | partial | 0 | 200 × 1，httpx，32 条目标日公开消息链接 | Access investigation only. Date coverage has not been verified.；Public messages observed. Publisher article identity not verified for these links. |
| Economist.kg (telegram_economist) | partial | 0 | 200 × 1，httpx，15 条目标日公开消息链接 | Access investigation only. Date coverage has not been verified.；Public messages observed. Publisher article identity not verified for these links. |
| Kaktus Media (telegram_kaktus) | date_unverified | 0 | 尚无已确认的 URL | Access investigation only. Date coverage has not been verified.；No channel confirmed from accessible publisher pages；No channel handle found on successfully fetched publisher pages |

## 日期与内容证据

- 政府 API 保留原字段和时区假设。国家银行用列表日期，内阁优先用详情标注。政策 PDF 列表上的日期语义仍需独立核实。
- 媒体查回发布者原页核实发布日期。RSS 时间和 sitemap lastmod 只供发现。需要保留的冲突日期写入 needs_review。
- Telegram 只保存经过官网指向确认的公开频道证据。目标日消息链接作为调查记录保留。
- Google News 五组查询的历史参数已构造，robots 禁止自动请求。本轮没有索引或重定向证据。
- 站点未覆盖、日期未核验、请求失败或权限限制均不代表该站在目标日无新闻。

