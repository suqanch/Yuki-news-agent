# Kyrgyzstan Tier 1 News Collection POC

[简体中文](README_zh.md)

## Running the crawler

Run these commands from the `undp-crawler/` directory using the existing uv virtual environment. Configure the HTTP proxy through environment variables. TLS certificate verification remains enabled.

```sh
source .venv/bin/activate
export https_proxy=http://127.0.0.1:7897 http_proxy=http://127.0.0.1:7897
python main.py --probe
python main.py --date 2026-12-17 --source economy
python main.py --date 2026-12-17 --source nbkr
python main.py --date 2026-12-17
```

The probe prints its findings. Omit `--source` to run all eight Tier 1 sources in sequence.

## How it works

1. `main.py` parses command-line arguments and calls `access.probe` or `runner.run_crawler`.
2. `config.py` defines institutions, entry points, languages, time zones, timeouts, and retries. `access.py` handles requests, robots.txt rules, redirects, and rate limits. `runner.py` creates an `Access` instance for each run and a separate `models.CollectionContext` for each source. `run_source` isolates source failures.
3. In `collectors/`, `egov.py` uses HTTPX to access the shared government portal for `economy`, `finance`, `digital`, and `agriculture`. `parliament.py` reads listings and article pages with HTTPX. `nbkr.py` fetches static pages with Scrapling Fetcher. `cabinet.py` uses macOS system curl for its certificate trust chain and Scrapling for parsing. `president.py` checks whether access is permitted.
4. Collectors produce `models.ArticleInput` records. `processing/text.py` cleans HTML, `processing/dates.py` handles dates and times, and `processing/article.py` validates articles, merges language versions, and deduplicates by source and article ID.
5. `storage/files.py` saves responses and JSON. `storage/attachments.py` manages attachments and checks whether they have already been downloaded. `storage/reports.py` writes manifests, review queues, summaries, and logs. See the [source access report](docs/source_access_report.md).

## Tests

```sh
python -m unittest discover -s tests -v
python test-env.py
python test-env.py --browser
```

Unit tests use mocked requests and temporary directories. `tests/test_replay.py` reads archived responses from `data/2026-12-17` and replays them twice. It compares manifests and article fields, excluding fetch timestamps and raw file paths. Tests skip unavailable fixtures. The Cabinet's English-language page was unavailable in the archive, so the test simulates a missing response. The President's site has no archived articles to replay. Because the archive contains no policy attachments, mocked responses test attachment reuse.

The project pins Scrapling to 0.5.4. Scrapling 0.5 removed `DynamicFetcher`. Browser-based fetching uses `StealthyFetcher`. By default, `test-env.py` checks imports. With `--browser`, it launches the installed Chrome browser and loads a temporary local page. The production crawler runs without a browser. See the [environment report](docs/environment.md).

## Adding a source

Register the institution and its entry point in `config.py`. For a department on the shared portal, add it to `MINISTRIES` to reuse `EgovCollector`. For another site, implement `collect(ctx)` in `collectors/`. Use `ctx.access` to fetch responses, archive them with `save_raw_response`, and pass an `ArticleInput` to `process_article`. Register the collector with `runner.run_source`, check `collection_method` in `models`, and add tests for pagination, dates, and failures. Confirm access is permitted before testing against live pages.

## Reviewing the results

The crawler filters by calendar day in `Asia/Bishkek`. Date-only records keep their original precision. Publication timestamps without a time zone are treated as local time, and the project has yet to independently confirm that these timestamps represent first publication. Event dates mentioned in article text are excluded from filtering. Synchronization between the portal APIs and the independent ministry sites remains unverified. Results cover the sections the crawler could access. For the shared portal, pagination checks that two consecutive full pages predate the target day and compares the ordering across page boundaries. Parliament's pinned articles are checked separately. Unusually ordered or backdated items may still appear on later pages.

In `data/<date>/`, `summary.json` reports the latest attempt for each institution, while `manifest.csv` combines all successfully saved records. A failed rerun can leave earlier records in the manifest, so interpret these counts separately. `articles_discovered` counts scanned listing entries across dates. `articles_in_date_range` counts target-day records with valid article bodies. `articles_downloaded` counts unique records by institution and article ID. `languages` counts languages with article text.

The `raw/` directory stores listings that can span multiple dates and the original article pages. The `raw_files` field in each article points to its source files. National Bank titles are left blank when the bank provides no explicit title. Different IDs remain separate even when titles match. Automatic attachment detection covers public links with document extensions. Attachment metadata without a direct link requires review. The crawler downloads attachments and leaves their text unparsed. Check `errors` for failures or coverage gaps and `needs_review.csv` for uncertain dates or article bodies. Run only one process that writes to a given date directory at a time.

## Historical collection across all sources

Run these commands from `undp-crawler/` with the existing `.venv/bin/python`. The all-source workflow uses `data/<date>-full` by default. The original government-only commands and historical output directories remain available.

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

Use `--survey-file /tmp/undp-survey/routes.json` to supply the current survey results. When this option is omitted, the crawler reads the survey evidence included with the project. Survey responses are for local analysis, and the report references the detailed URL records. The survey's `--resume` option requires the same date and output directory. The manifest is built from records already saved to disk, and `last_attempt_new_records` counts records written in the most recent collection or replay.

- `discovery/sources.json` lists the institutions, media outlets, queries, and Telegram publishers in scope. See the [all-source access report](docs/all_sources_access_report.md) for observed access status, public entry points, and coverage.
- `collectors/publisher.py` reads verified RSS feeds, daily archives, date-based pagination, sitemaps, or country listings. It checks article bodies and publication dates at the publisher. Candidates with unverified dates, languages, or titles go to `needs_review`.
- `full.py` dispatches the implemented collectors by tier and source and reports survey findings for sources still awaiting integration. Some public sites still need date archive support or access verification. Failed-run retries cover implemented collection routes.
- `storage/export.py` builds a compact ZIP for upload and validates each article's date, source, file path, text status, and SHA-256 checksum. Raw response and attachment paths point to the complete local archive.
- Selector, RSS, XML, and ZIP tests can run offline. Coverage is based on the latest observed survey and collection results.

Attachment downloads use verified public direct links. The upload ZIP omits PDFs when no readable text can be extracted. News records are deduplicated by publisher and canonical URL. Language versions remain separate when the publisher provides no confirmed correspondence between them.
