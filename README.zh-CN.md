<div align="center">

# 🇰🇬 UNDP Kyrgyzstan · 每日情报简报

### 从数百篇新闻，到一份管理层看得懂、查得到出处的英文日报

[English](README.md) · **简体中文**

![Stage: POC](https://img.shields.io/badge/%E9%98%B6%E6%AE%B5-POC-2563EB?style=for-the-badge)
![Collection: Working](https://img.shields.io/badge/%E6%96%B0%E9%97%BB%E9%87%87%E9%9B%86-%E5%B7%B2%E8%B7%91%E9%80%9A-059669?style=for-the-badge)
![Report: Pending validation](https://img.shields.io/badge/AI%E6%97%A5%E6%8A%A5-%E5%BE%85%E9%AA%8C%E8%AF%81-D97706?style=for-the-badge)

**Daily Political, Donor, and Partnership Intelligence Briefing**

吉尔吉斯斯坦 · 政府政策 · 发展合作 · 经济金融 · 政治动态

[项目成果](#项目成果) · [工作流程](#工作流程) · [覆盖情况](#覆盖情况) · [日报示范](#日报示范) · [演示入口](#演示入口)

</div>

---

## 一分钟看懂

每天都有大量政府公告、新闻和国际合作信息，分散在不同网站，有的用俄语，有的用吉尔吉斯语，也有英文。人工逐个打开网站、阅读、翻译、核对，再写报告，既耗时又容易漏掉重要消息。

**我们正在建设一套每天替管理层收集、整理和筛选公开信息的助手。** 它先把新闻下载成整齐的数据，再由 AI 找出重要事件和原文证据，最后形成一份英文简报草稿，交给人工复核。不是让 AI 自己编新闻，也不替管理层做决定。

> [!NOTE]
> **目前已完成第一版新闻采集和数据打包，日报写作规则已经编写。** AI 读取本次完整数据包、生成和复核正式日报的端到端流程仍待验证。这是原型项目（POC，验证方案能否行得通），不是已上线的生产系统。

## 项目成果

<div align="center">

| 🔎 调查范围 | 🏛️ 已取得新闻 | 📰 文章记录 | 🌐 多语言正文 |
| :---: | :---: | :---: | :---: |
| **52** 项来源及渠道 | **11** 个发布者 | **531** 条 | **551** 份 |

![Government 25](https://img.shields.io/badge/%E6%94%BF%E5%BA%9C%E5%8F%8A%E5%A4%AE%E8%A1%8C-25%E6%9D%A1-2563EB?style=flat-square)
![Media 506](https://img.shields.io/badge/%E5%AA%92%E4%BD%93-506%E6%9D%A1-0891B2?style=flat-square)
![Tests 24](https://img.shields.io/badge/%E8%87%AA%E5%8A%A8%E5%8C%96%E6%B5%8B%E8%AF%95-24%E9%A1%B9%E9%80%9A%E8%BF%87-059669?style=flat-square)
![Review 2](https://img.shields.io/badge/%E6%97%A5%E6%9C%9F%E5%86%B2%E7%AA%81%E5%BE%85%E6%A0%B8-2%E6%9D%A1-D97706?style=flat-square)

</div>

| 本次历史回采 | 已交付内容 |
| --- | --- |
| 目标日期 | 2026-12-17，比什凯克当地时间 00:00 至次日 00:00（不含） |
| 最新采集包 | 2026-12-23 的回采结果 |
| 数据规模 | 约 97 万字符，约 1.14 MB 的 ZIP 数据包 |
| 三种语言 | 俄语 318 份 · 吉尔吉斯语 161 份 · 英语 72 份 |
| 质量检查 | ZIP 可解压，记录数与日期窗口通过程序校验；另有 2 条日期冲突独立待核 |

> 531 是文章记录数，不是 531 个独立事件，也不是 52 个渠道全部采集成功。现存记录被程序标记为全文，但个别正文仍存在占位内容、部分首次发布时间和时区需要人工核实。

## 工作流程

### 从新闻网站到管理层桌面

```mermaid
flowchart TD
    subgraph S["01  ·  公开信息雷达"]
        direction LR
        S1["政府 / 议会 / 央行"]
        S2["捐助方 / 联合国"]
        S3["新闻媒体"]
        S4["RSS / 社交渠道"]
    end
    subgraph C["02  ·  自动采集与数据准备  |  已实现，覆盖有缺口"]
        direction TB
        W["HTTPX + Scrapling<br/>下载网页、读取公开接口"]
        P["提取文章<br/>标题 · 正文 · 语言 · 发布日期 · 链接"]
        Q{"日期与内容检查"}
        Z[("531 条文章 · JSON ZIP")]
        R["待核队列<br/>冲突日期 / 内容异常"]
        W --> P --> Q
        Q -->|"符合当前规则"| Z
        Q -->|"证据不足"| R
    end
    subgraph A["03  ·  AI 报告工作流  |  Skill 已编写，联调待验证"]
        direction TB
        E["筛选重要新闻<br/>合并跨语言、跨网站的同一事件"]
        F["事实与证据库<br/>每条事实保留原文链接和段落"]
        D["七节英文日报草稿<br/>事实 · 影响研判 · 行动建议"]
        E -.-> F -.-> D
    end
    H["04  ·  管理层人工复核<br/>确认信息后才可使用，不自动分发"]
    S --> W
    Z -.->|"ZIP + 写作 Skill"| E
    D -.-> H

    classDef source fill:#E0F2FE,stroke:#0284C7,color:#0C4A6E,stroke-width:1px;
    classDef ready fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px;
    classDef planned fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A,stroke-width:2px,stroke-dasharray:5 3;
    classDef review fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px;
    class S1,S2,S3,S4 source;
    class W,P,Q,Z ready;
    class E,F,D planned;
    class R,H review;
    style S fill:#F0F9FF,stroke:#7DD3FC,color:#075985,stroke-width:1px;
    style C fill:#F0FDF4,stroke:#86EFAC,color:#14532D,stroke-width:1px;
    style A fill:#EFF6FF,stroke:#93C5FD,color:#1E3A8A,stroke-width:1px;
```

**🟢 实线、绿色**：已有程序及实际采集结果　 **🔵 虚线、蓝色**：计划中的智能体处理流程，尚待端到端验证　 **🟠 橙色**：人工核查

### 两种工具，一句话说清

| 工具 | 负责什么 |
| --- | --- |
| [HTTPX](https://github.com/encode/httpx) | 像浏览器一样向网站请求信息，下载公开网页、接口数据和文件 |
| [Scrapling](https://github.com/D4Vinci/Scrapling) | 像一把剪刀，从复杂网页中找出真正的标题、正文、日期和链接 |

Python 把两者连起来，按日期调度不同网站；RSS（网站主动发布新闻更新的订阅入口）、站点地图和历史新闻栏目帮助找到目标文章。系统保留原始响应、失败记录和数据来源，便于追查。不能合法访问的网站不强行突破限制。

## 覆盖情况

```mermaid
pie showData
    title 531 条记录的实际构成
    "媒体" : 506
    "政府、议会及央行" : 25
```

| 来源类型 | 调查项 | 本次文章 | 当前状态 |
| --- | ---: | ---: | --- |
| 政府、议会、央行 | 8 | **25** | 🟡 6 家取得新闻，2 家无目标日记录 |
| 捐助方、国际金融机构、联合国 | 16 | **0** | 🟠 已调查入口，历史目标日覆盖待核 |
| 新闻媒体 | 14 | **506** | 🟡 5 家取得新闻，其余受限或待核 |
| Google News、Telegram 等发现渠道 | 14 | **0** | 🟠 发现链接，不等于取得全文 |
| **合计** | **52** | **531** | **11 个发布者实际取得记录** |

<details>
<summary><b>点击展开：哪些网站已经取得文章？</b></summary>

| 政府、议会、央行 | 文章 | 媒体 | 文章 |
| --- | ---: | --- | ---: |
| 国家银行 | 9 | Kabar | 260 |
| 议会 | 5 | 24.kg | 173 |
| 农业部 | 4 | Economist.kg | 56 |
| 经济与商务部 | 3 | K-News | 14 |
| 内阁 | 3 | Vesti.kg | 3 |
| 财政部 | 1 | | |
| **小计** | **25** | **小计** | **506** |

总统府官网自动访问规则限制；数字发展部独立网站返回 502，政府统一门户没有匹配到目标日新闻。内阁、央行覆盖仍需核查。3 个已确认的公开 Telegram 频道另找到 74 条目标日消息链接，仅作为发现线索，不计入 531 条。

</details>

> [!IMPORTANT]
> **当前最大短板不是文章不够多，而是来源覆盖不均衡。** 约 95% 的记录来自媒体，捐助方官网尚无已核验的目标日全文。不能因此判断当天没有合作新闻，也不能把长时间无结果当作完整监控。

## 日报示范

### 一条有出处的事实，怎样变成有用的信息？

下面的示范取自本次已下载的农业部文章，不是智能体已生成的正式日报。

| 原始新闻 | 证据与简报处理 |
| --- | --- |
| 🏛️ 农业部，2026-12-17 | [查看政府门户俄文原文](https://egov.kg/ru/ministry/agriculture/news/53854) |
| 📌 事实 | 原文第 3 段称，某农业合作社通过 A Bank 获得 1,300 万吉尔吉斯斯坦索姆优惠贷款，年利率 3%。发布日期来自接口 `publishedAt`，当地时区为假设。 |
| 📂 放在哪里 | 主要放在经济与金融动态，必要时政府动态引用同一事实，不重复写整篇新闻。 |
| 💡 对 UNDP 的潜在意义 | 可作为了解农业融资政策的线索；如需进一步评估合作机会，应补充证据。不能据此宣称 UNDP 已参与项目。 |

```mermaid
flowchart LR
    A["同一事件的多语言新闻"] --> B["统一事件记录"]
    B --> C["可核实事实 + 原文证据"]
    C --> D["主章节<br/>经济、政府、发展合作或政治"]
    D --> E["摘要与 UNDP 影响研判"]
    E --> F["人工确认"]
    classDef input fill:#E0F2FE,stroke:#0284C7,color:#0C4A6E;
    classDef evidence fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px;
    classDef output fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A;
    classDef human fill:#FEF3C7,stroke:#D97706,color:#78350F;
    class A,B input;
    class C evidence;
    class D,E output;
    class F human;
```

这是已编写的日报 Skill（智能体写作规则）所规定的处理逻辑，跨来源事件归并和章节生成效果仍需实际验证。

### 管理层每天将看到什么？

| 章节 | 用最简单的话解释 |
| --- | --- |
| **01 · Executive Summary** | 今天最值得关注的几件事（最多一页） |
| **02 · Government Developments** | 政府正在做什么、哪些政策有变化 |
| **03 · Donor and Development Partner Updates** | 国际机构和捐助方有哪些合作、项目或资金动向 |
| **04 · Economic and Financial Developments** | 经济、财政、金融和投资有什么变化 |
| **05 · Political Developments** | 政治、议会、立法和治理有什么重要动态 |
| **06 · Potential Implications for UNDP Kyrgyzstan** | 上述事实可能给 UNDP 带来什么机会或风险 |
| **07 · Recommended Management Follow-up Actions** | 管理层是否需要跟进，建议谁来负责（最多五条） |

先整理第 02–05 节的事实，再据此生成摘要、影响研判和行动建议。事实与研判分开；重要事实保留官方原文链接和可定位的段落或页码。无法核实就标明，不编造。

## 下一步

```mermaid
flowchart LR
    A["✓ 采集 POC<br/>已取得 531 条记录"] --> B["✓ 数据交付<br/>ZIP + 日报 Skill"]
    B -.-> C["下一步<br/>优化爬虫与质量控制"]
    C -.-> D["随后<br/>Agent 真实数据联调"]
    D -.-> E["后续<br/>扩充高价值来源与定时运行"]
    classDef done fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px;
    classDef next fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px;
    classDef future fill:#E2E8F0,stroke:#64748B,color:#334155,stroke-dasharray:5 3;
    class A,B done;
    class C next;
    class D,E future;
```

**眼下先不扩大网站名单**，优先让现有爬虫更稳定：

- 修复重复运行时旧全文可能被摘要覆盖的问题，失败不丢数据。
- 去掉写死的日期，确保换一天也能正确采集、统计和出包。
- 优化容易因网页小改动失效的正文提取，统一重试、限速、访问许可和失败恢复。
- 用真实存档重复测试，在此基础上验证内部 Agent 能否完整读取数据、正确归并事件并生成可追溯的七节英文日报。
- 后续才补齐高价值官方与捐助方来源，并验证连续多日运行；暂不自动分发。

## 演示入口

| 想看什么？ | 打开哪里？ |
| --- | --- |
| 实际采集了哪些网站 | [全来源采集调查](undp-crawler/docs/all_sources_access_report.md) |
| 如何证明结果经过程序校验 | [数据质量记录](undp-crawler/docs/data_quality.json) |
| 如何指示 AI 撰写日报 | [日报生成 Skill](UNDP_Daily_Briefing_SKILL.md) |
| 如何运行爬虫 | [爬虫技术文档](undp-crawler/README.md) |
| 实际新闻数据包 | 本地 `undp-crawler/exports/undp_articles_2026-12-17.zip`（审查分享权限后再提交或传输） |

已有 Python 虚拟环境时，在仓库根目录运行以下命令，可用现存 ZIP 进行完整性检查，无需重新访问网站：

```bash
cd undp-crawler
.venv/bin/python -B main.py --validate-zip exports/undp_articles_2026-12-17.zip
```

<details>
<summary><b>技术人员：项目结构</b></summary>

```text
.
├── UNDP_Daily_Briefing_SKILL.md    # 英文日报生成规则
└── undp-crawler/
    ├── main.py                   # 统一启动入口
    ├── collectors/               # 各网站采集
    ├── discovery/                # 来源登记与访问调查
    ├── processing/               # 正文、日期与文章处理
    ├── storage/                  # JSON、附件、清单、ZIP
    ├── docs/                     # 调查及质量证据
    ├── tests/                    # 自动化测试
    └── exports/                  # 本地交付数据包
```

</details>

---

<div align="center">

**把公开信息变成有出处、可复核、可行动的管理层信息。**

UNDP Kyrgyzstan briefing prototype · 数据证据截至 2026-12-23 · 展示版 2026-12-29

</div>
