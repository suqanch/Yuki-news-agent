<div align="center">

# 🇰🇬 UNDP Kyrgyzstan · Daily Intelligence Briefing

### From hundreds of news articles to one clear, traceable management briefing

**English** · [简体中文](README.zh-CN.md)

![Stage: POC](https://img.shields.io/badge/Stage-POC-2563EB?style=for-the-badge)
![Collection: Working](https://img.shields.io/badge/Collection-Working-059669?style=for-the-badge)
![Report: Pending validation](https://img.shields.io/badge/AI%20Briefing-Validation%20Pending-D97706?style=for-the-badge)

**Daily Political, Donor, and Partnership Intelligence Briefing**

Kyrgyzstan · Government · Development Partnerships · Economy · Politics

[Results](#results) · [How it works](#how-it-works) · [Coverage](#coverage) · [Briefing example](#briefing-example) · [Demo](#demo)

</div>

---

## The idea in one minute

Every day, government announcements, news stories and international cooperation updates appear on many websites in Russian, Kyrgyz and English. Checking them one by one, translating, verifying and preparing a report takes time, and important developments may be missed.

**We are building an assistant that collects, organises and filters public information for management.** First, it downloads and structures articles. Then AI is intended to identify important events and supporting evidence and produce an English briefing draft for human review. It does not invent news or make decisions on behalf of management.

> [!NOTE]
> **The first collection and data-packaging workflow is working, and the briefing-writing instructions have been prepared.** End-to-end validation of the AI assistant reading the complete package, drafting and reviewing the briefing is still pending. This is a proof of concept (POC), not a production deployment.

## Results

<div align="center">

| 🔎 Watchlist surveyed | 🏛️ Publishers with records | 📰 Article records | 🌐 Language texts |
| :---: | :---: | :---: | :---: |
| **52** entries and channels | **11** publishers | **531** records | **551** texts |

![Government 25](https://img.shields.io/badge/Government%20%26%20Central%20Bank-25-2563EB?style=flat-square)
![Media 506](https://img.shields.io/badge/Media-506-0891B2?style=flat-square)
![Tests 24](https://img.shields.io/badge/Automated%20Tests-24%20Passed-059669?style=flat-square)
![Review 2](https://img.shields.io/badge/Date%20Conflicts-2%20For%20Review-D97706?style=flat-square)

</div>

| Historical collection run | Delivered results |
| --- | --- |
| Target day | 17 December 2026, 00:00 to 00:00 the following day (exclusive), Bishkek local time |
| Latest collection package | Historical collection completed on 23 December 2026 |
| Data volume | Approximately 970,000 characters in a ZIP of about 1.14 MB |
| Three languages | 318 Russian · 161 Kyrgyz · 72 English texts |
| Quality checks | ZIP integrity, record counts and date-window checks passed; 2 date-conflict records held separately for review |

> 531 means article records, not 531 distinct events or complete coverage of all 52 watchlist entries. The records are labelled as full text by the program, but some contain placeholder material; certain first-publication dates and time zones still require review.

## How it works

### From public websites to the management desk

```mermaid
flowchart TD
    subgraph S["01  ·  Public information radar"]
        direction LR
        S1["Government / parliament / central bank"]
        S2["Donors / United Nations"]
        S3["News media"]
        S4["RSS / social channels"]
    end
    subgraph C["02  ·  Collection and data preparation  |  Implemented, partial coverage"]
        direction TB
        W["HTTPX + Scrapling<br/>Download pages and public API data"]
        P["Extract articles<br/>Title · text · language · date · link"]
        Q{"Date and content checks"}
        Z[("531 article records · JSON ZIP")]
        R["Review queue<br/>Date conflicts / content issues"]
        W --> P --> Q
        Q -->|"Meets current rules"| Z
        Q -->|"Insufficient evidence"| R
    end
    subgraph A["03  ·  AI briefing workflow  |  Skill prepared, integration pending"]
        direction TB
        E["Select important news<br/>Group the same events across languages and sources"]
        F["Facts and evidence<br/>Original links and supporting paragraphs"]
        D["Seven-section English draft<br/>Facts · implications · suggested actions"]
        E -.-> F -.-> D
    end
    H["04  ·  Human management review<br/>Approve before use; no automatic distribution"]
    S --> W
    Z -.->|"ZIP + briefing-writing Skill"| E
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

**🟢 Green / solid lines:** implemented with actual collection results　 **🔵 Blue / dashed lines:** intended AI workflow, pending end-to-end validation　 **🟠 Amber:** human review

### Two tools, explained simply

| Tool | What it does |
| --- | --- |
| [HTTPX](https://github.com/encode/httpx) | Requests public information from websites, downloading pages, API data and files |
| [Scrapling](https://github.com/D4Vinci/Scrapling) | Finds the useful parts of a webpage: the real title, article text, date and link |

Python connects these tools and runs the appropriate collection routine for each source and date. RSS news feeds, sitemaps and historical news archives help locate articles. Original responses, errors and source information are retained for investigation. Access restrictions are respected rather than bypassed.

## Coverage

```mermaid
pie showData
    title Composition of the 531 collected records
    "Media" : 506
    "Government, parliament and central bank" : 25
```

| Source group | Entries surveyed | Collected records | Current position |
| --- | ---: | ---: | --- |
| Government, parliament and central bank | 8 | **25** | 🟡 6 institutions with records; 2 without records for the target day |
| Donors, international financial institutions and UN | 16 | **0** | 🟠 Public entry points investigated; historical coverage not verified |
| News media | 14 | **506** | 🟡 5 publishers with records; others restricted or unverified |
| Google News, Telegram and discovery channels | 14 | **0** | 🟠 Discovery links are not full articles |
| **Total** | **52** | **531** | **11 publishers with collected records** |

<details>
<summary><b>Expand: which publishers supplied articles?</b></summary>

| Government, parliament and central bank | Records | Media | Records |
| --- | ---: | --- | ---: |
| National Bank | 9 | Kabar | 260 |
| Parliament | 5 | 24.kg | 173 |
| Ministry of Agriculture | 4 | Economist.kg | 56 |
| Ministry of Economy and Commerce | 3 | K-News | 14 |
| Cabinet | 3 | Vesti.kg | 3 |
| Ministry of Finance | 1 | | |
| **Subtotal** | **25** | **Subtotal** | **506** |

The President's official website restricts automated access. The Ministry of Digital Development's independent site returned HTTP 502; the shared government portal had no matching target-day item. Cabinet and central-bank coverage still requires checks. Separately, three confirmed public Telegram channels provided 74 links from the target day, retained as discovery leads and not included in the 531 records.

</details>

> [!IMPORTANT]
> **The main gap is uneven source coverage, rather than a low article count.** Around 95% of records come from media. No target-day full texts have yet been verified directly from development partner sites. This does not establish that there were no donor or partnership developments that day.

## Briefing example

### How a sourced fact becomes useful management information

This walkthrough uses an actual downloaded Ministry of Agriculture article. It is an illustration, not an AI-generated or approved daily briefing.

| Original news | Evidence and potential briefing treatment |
| --- | --- |
| 🏛️ Ministry of Agriculture, 17 December 2026 | [Original Russian-language article on the government portal](https://egov.kg/ru/ministry/agriculture/news/53854) |
| 📌 Fact | Paragraph 3 states that an agricultural cooperative received a preferential loan of KGS 13 million through A Bank at an annual rate of 3%. Publication date is taken from the API's `publishedAt`; the local time-zone assignment is an assumption. |
| 📂 Where it belongs | Primarily Economic and Financial Developments; Government Developments may cite the same fact where useful, without repeating the article. |
| 💡 Potential relevance for UNDP | A lead for understanding agricultural financing policy. Further evidence would be needed to assess possible cooperation. The article does not establish UNDP involvement. |

```mermaid
flowchart LR
    A["News in different languages"] --> B["One event record"]
    B --> C["Verified facts + source evidence"]
    C --> D["Primary fact section<br/>Economy, government, donors or politics"]
    D --> E["Executive summary and UNDP implications"]
    E --> F["Human review"]
    classDef input fill:#E0F2FE,stroke:#0284C7,color:#0C4A6E;
    classDef evidence fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px;
    classDef output fill:#DBEAFE,stroke:#2563EB,color:#1E3A8A;
    classDef human fill:#FEF3C7,stroke:#D97706,color:#78350F;
    class A,B input;
    class C evidence;
    class D,E output;
    class F human;
```

This is the processing logic laid out in the prepared briefing Skill (instructions for the AI assistant). Actual cross-source event grouping and section generation still require validation.

### What will management see each day?

| Section | In plain language |
| --- | --- |
| **01 · Executive Summary** | The most important developments of the day (one page maximum) |
| **02 · Government Developments** | What the government is doing and what policies are changing |
| **03 · Donor and Development Partner Updates** | Cooperation, projects and funding developments involving international partners |
| **04 · Economic and Financial Developments** | Changes in the economy, public finances, finance and investment |
| **05 · Political Developments** | Important political, parliamentary, legislative and governance developments |
| **06 · Potential Implications for UNDP Kyrgyzstan** | What the established facts could mean for UNDP, including potential opportunities and risks |
| **07 · Recommended Management Follow-up Actions** | Whether management should follow up and who could be responsible (up to five actions) |

Facts are organised in sections 02–05 first. The summary, implications and proposed actions then draw on those facts. Distinguish facts from analysis; retain official original links and identifiable supporting paragraphs or page numbers for important factual claims. State uncertainty instead of inventing missing information.

## Next steps

```mermaid
flowchart LR
    A["✓ Collection POC<br/>531 article records"] --> B["✓ Data delivery<br/>ZIP + briefing Skill"]
    B -.-> C["Next<br/>Crawler reliability and data quality"]
    C -.-> D["Then<br/>AI assistant integration test"]
    D -.-> E["Later<br/>High-value sources and scheduled runs"]
    classDef done fill:#DCFCE7,stroke:#16A34A,color:#14532D,stroke-width:2px;
    classDef next fill:#FEF3C7,stroke:#D97706,color:#78350F,stroke-width:2px;
    classDef future fill:#E2E8F0,stroke:#64748B,color:#334155,stroke-dasharray:5 3;
    class A,B done;
    class C next;
    class D,E future;
```

**The immediate priority is not to expand the watchlist further**, but to make the existing crawler more dependable:

- Prevent re-runs from replacing previously saved full text with incomplete summaries or losing evidence.
- Remove hard-coded dates so changing the target day produces accurate collection, statistics and packages.
- Improve fragile webpage extraction and unify retries, request limits, access checks and failure recovery.
- Replay real archived responses and then test whether the internal AI assistant can read the full package, group events correctly and produce a traceable seven-section English draft.
- Subsequently address high-value official and donor sources and validate successive daily runs; no automatic distribution at this stage.

## Demo

| What would you like to see? | Where to find it |
| --- | --- |
| Which sources were investigated and collected | [Full source access report](undp-crawler/docs/all_sources_access_report.md) |
| Evidence of programmatic quality checks | [Data quality record](undp-crawler/docs/data_quality.json) |
| How the AI should write the briefing | [Briefing generation Skill](UNDP_Daily_Briefing_SKILL.md) |
| How to run the crawler | [Crawler technical documentation](undp-crawler/README.md) |
| The actual article package | Local `undp-crawler/exports/undp_articles_2026-12-17.zip` (review sharing permissions before committing or transferring) |

With the existing Python environment available, run this from the repository root to check the saved ZIP without revisiting the source websites:

```bash
cd undp-crawler
.venv/bin/python -B main.py --validate-zip exports/undp_articles_2026-12-17.zip
```

<details>
<summary><b>For technical readers: project structure</b></summary>

```text
.
├── UNDP_Daily_Briefing_SKILL.md    # English briefing-writing guidance
└── undp-crawler/
    ├── main.py                   # Main entry point
    ├── collectors/               # Site-specific collection
    ├── discovery/                # Source registry and access surveys
    ├── processing/               # Text, date and article processing
    ├── storage/                  # JSON, attachments, manifests and ZIP
    ├── docs/                     # Survey and quality evidence
    ├── tests/                    # Automated tests
    └── exports/                  # Local delivery package
```

</details>

---

<div align="center">

**Turning public information into traceable, reviewable, actionable management intelligence.**

UNDP Kyrgyzstan briefing prototype · Collection evidence as of 23 Dec 2026 · Demo edition 29 Dec 2026

</div>
