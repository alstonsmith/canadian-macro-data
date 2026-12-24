# Spec: Canadian public data explorer (working title)

Status: DRAFT for review. Source of truth once approved. Vision and research: `BRIEF.md`, `DATA_SOURCES.md`.

## Objective

A local, open-source Python app that fetches public Canadian government data, stores it locally, and produces sourced charts and short narratives. Alston reviews and approves outputs, then posts them by hand (e.g. Substack). Others can clone the repo and run the same pipeline themselves.

The project is also a working example of analytics engineering: raw data is loaded unchanged, then modelled into tested and documented tables that charts, exports and the number check all read from. Each derived figure has one definition. (Added 2026-12-24.)

**Users**
- Author (Alston): runs the pipeline, reviews drafts, exports publish packages.
- Repo downloader: installs, runs with their own local setup, regenerates data and outputs.
- Readers: see only the exported charts and text, so sourcing, licence attribution and accuracy are held to a public-publication bar.

**Success** = the first slice (below) runs end to end: fetch, store, chart, number-checked narrative, human approval, export. A fresh clone reproduces it.

### Scope
- **Slice 1 (this spec's build target):** StatCan CPI (table 18-10-0004-01) + Bank of Canada policy interest rate.
- **Slice 1b, more Bank of Canada series (added 2026-12-05, approved by the author as new data sources):** the USD/CAD daily exchange rate (Valet series `FXUSDCAD`, value of one US dollar in Canadian dollars) and the 2-, 5- and 10-year Government of Canada benchmark bond yields (`BD.CDN.2YR.DQ.YLD`, `BD.CDN.5YR.DQ.YLD`, `BD.CDN.10YR.DQ.YLD`, daily). Series ids were confirmed against the live Valet series list on 2026-12-04. Each series is its own catalog dataset (one series per dataset, so no schema change). Other exchange-rate currencies and other Bank series are not in scope.
- **Slice 2, more StatCan tables (added 2026-12-05):** labour force 14-10-0287-01, GDP by industry 36-10-0434-01, population 17-10-0009-01. They reuse the CPI code path. The table ids come from `DATA_SOURCES.md` and could not be confirmed from StatCan's table pages (403 response), so the first task for each confirms the table's metadata through the WDS, and the exact series to chart is agreed with the author before it is built.
- **CMHC housing data (revised 2026-12-24):** CMHC's Licence Agreement for the Use of Data (published 2018-05-30) allows use, publication and sale with attribution, although its website terms (2018-03-31) limit site content to personal use and neither says which prevails. The author judged the project's use cases covered and will not write to CMHC. CMHC housing starts, under construction and completions are collected **only from the Statistics Canada open tables** that publish them, using the CPI code path. Nothing is fetched automatically from CMHC's own website or Housing Market Information Portal, because no terms found address automated access.
- **Later phases** (same architecture, each gets a `/plan` extension; not specified in detail here): Census Profile, IRCC, CER, Dept. of Finance.
- **Out of scope:** health and climate data, user accounts, real-time data, predictive models, hosting or deployment, any automatic publishing, workflow orchestrators (such as Dagster), containers and cloud data warehouses.

Phase 0 (capability map) skipped: slice 1 is one pipeline. Revisit if later phases diverge from the shared pipeline.

## Assumptions (correct me)
1. Python 3.12+, macOS first; Linux should work.
2. The local machine is an Apple Silicon Mac with 16GB+ RAM (to confirm). The Ollama model name is a config setting, with the default chosen after testing.
3. Chart design follows the `dataviz` skill conventions (accessible colour, labels).
4. Narratives are English only in slice 1.
5. CPI series choice for slice 1: all-items, Canada, plus year-over-year % change computed from stored index values (computation shown in the export, not invented).

## Tech stack
| Concern | Choice |
|---|---|
| Language | Python 3.12+ |
| Web UI | FastAPI + Jinja2 templates + HTMX (local, server-rendered, no JS build) |
| Charts | matplotlib, exporting PNG + SVG |
| Loading and revision history | SQLite (stdlib `sqlite3`) |
| Modelling and derived figures | dbt models on DuckDB, reading the SQLite data (approved 2026-12-24) |
| Data tests | dbt tests for the data, pytest for the Python code |
| Automated checks | GitHub Actions: tests, lint, format, type check and (once it exists) `dbt build`, on saved sample data only |
| Raw storage | Files on disk, unchanged, git-ignored |
| HTTP | `httpx` with throttling, on-disk response cache, retry/backoff |
| Scheduler | APScheduler, in-app, daily check |
| Narrative model | Local, via Ollama HTTP API; no data leaves the machine |
| Tests | pytest; saved sample responses only, never live network |
| Lint/types | ruff, mypy |
| Packaging | `pyproject.toml`, `uv` |

All dependencies are subject to "Ask first" sign-off at plan time. Versions are pinned then, after checking each library's official docs.

## Commands (proposed; recorded in CLAUDE.md once the stack exists)
```
Install:   uv sync
Run app:   uv run uvicorn canadian_macro.web.app:app --reload
Refresh:   uv run python -m canadian_macro refresh [--source statcan|boc]
Narrate:   uv run python -m canadian_macro narrate <dataset-id>
Export:    uv run python -m canadian_macro export <dataset-id>
Test:      uv run pytest
Lint:      uv run ruff check . && uv run mypy src
```

## Project structure
```
src/canadian_macro/
  sources/        one module per source (statcan.py, boc.py): fetch + parse, no storage logic
  store/          SQLite schema, raw-file cache, change-only loading
  catalog.py      dataset registry: id, source, identifier, units, licence, attribution text
  charts/         matplotlib chart builders (PNG + SVG), alt text generation
  narrative/      prompt building, Ollama client, number checker, checklist
  export/         publish-package builder
  scheduler.py    daily refresh job; consults StatCan release schedule
  web/            FastAPI app, Jinja templates, HTMX partials
tests/
  fixtures/       saved sample responses (StatCan, BoC, Ollama)
  ...             mirrors src layout
transform/        dbt project: sources, staging, marts, tests, documentation
.github/          automated checks
data/             git-ignored: raw/ (unchanged downloads) and canadian_macro.sqlite
outputs/          committed publish packages: outputs/<dataset-id>/<YYYY-MM-DD>/
docs/             decisions, source notes
SPEC.md  tasks/plan.md  tasks/todo.md  BRIEF.md  DATA_SOURCES.md  CLAUDE.md  LICENSE (MIT, code)
```
Engine (`src/`, `tests/`, `docs/`) and results (`outputs/`) are separate top-level trees in one repo. Downloaders regenerate `data/`.

## Data model (approved 2026-11-12, changed with approval 2026-12-24; further schema change needs sign-off per CLAUDE.md)
One SQLite file. SQLite has no schemas, so tables carry the `core_` name prefix.

The dataset registry lives in code (`catalog.py`: id, source, source identifier such as `18-10-0004-01` or a BoC series id, title, units, scale factor, frequency, licence id, attribution text). There is no `dataset` table. `dataset_id` columns are plain text validated against the catalog in code.

**CORE schema**
- `core_data_fetch_log`: dataset id, fetched-at, raw file path, content hash, source release date.
- `core_data_raw_extracts`: dataset id, fetch id, series/coordinate, period, `valid_to_fetch_id` (empty while the row is current), `value` (TEXT, exact decimal string, nullable), `value_num` (REAL, best-effort float parse of `value`, convenience for analysis only, NULL if unparsable; the number checker and exports use `value`, never `value_num`), status flag (e.g. suppressed, estimated, revised), `is_current`.
- `core_narrative`: dataset id, fetch id, text, model name, prompt hash, check result, checklist result, approval state, timestamps.

**One observations table.** `core_data_raw_extracts` is the only table of observations. There are no per-series `raw_data_*` tables; per-series access comes from views and models.

**Revisions (change-only loading).** A row is inserted only when a (dataset, series, period) is new, or when its value or status differs from the current row. `fetch_id` is the download that introduced the row, and `valid_to_fetch_id` is the download that replaced it (empty while current). Closing a replaced row (setting `valid_to_fetch_id` and `is_current = 0`) is the only update ever made; values are never overwritten. Values are compared as the exact stored text, and a change to or from NULL counts as a change. A value that changes back is a new revision. A period that disappears from a later download stays current. A download whose bytes changed but whose values did not is still logged, and adds no rows. The whole load is one transaction.

Missing or suppressed values are stored as NULL with a status flag. They are never filled in or interpolated.

**Status values.** The status flag is one of a closed set (`Status` enum, stored as its lowercase string value; every row has one):
- `ok`: a normal reported value.
- `missing`: the source reported no value (null, absent, or empty string). Stored as NULL.
- `suppressed`: the source withheld the value (e.g. StatCan confidentiality). Stored as NULL.
- `estimated`: the source flags the value as an estimate.
- `revised`: the source flags the value as revised.

**Empty values are missing, not malformed.** A value that is null, absent from an observation, or an empty or whitespace-only string (`""`, `''`) is `value=None` with status `missing`. A non-empty value that is not a valid decimal (e.g. `"abc"`) is malformed and raises `ParseError`. Malformed means the response structure or a present value can't be trusted; missing means the source reported no value.

## Modelling layers
| Layer | What it holds | Example |
|---|---|---|
| Source | The observations table and the download log, as loaded | one row per value per revision |
| Staging | Typed and renamed columns, exact decimals | current rows for each series |
| Marts | Tables ready for charts and narratives | CPI with year-over-year change |

Derived figures are defined in marts and nowhere else. Charts, exports and the number check read from marts. Dataset details (units, source, licence, attribution) come from `catalog.py`, which stays the single place they are written. Revision history is captured at load time, not by dbt, because dbt only sees what is stored when it runs.

## Behaviour requirements

**Fetching**
- Official APIs and downloads only: StatCan WDS / full-table CSV, BoC Valet. No page scraping.
- Throttle, cache raw responses, back off on failure. StatCan limits are unconfirmed, so start conservative and confirm in the WDS user guide before the first live fetch.
- Raw downloads are saved unchanged under `data/raw/`; parsing writes only to SQLite.
- **Quarantine.** A response that downloads fine but fails to parse or validate (malformed JSON, `ParseError`, no observations) is never stored as raw data and writes nothing to SQLite. Its exact bytes are kept for audit in `data/quarantine/<dataset-id>/`, with a sidecar file holding the error message and timestamp, so subtle upstream format changes can be inspected. Only the newest 5 payloads per dataset are kept (the limit is a constant, `QUARANTINE_KEEP`); older ones are deleted. Re-quarantining identical bytes replaces the earlier entry rather than adding a second. Quarantined files are untrusted and git-ignored (under `data/`).
- Daily scheduled check uses the StatCan release-schedule JSON to skip tables with no new release. BoC series are checked daily with caching.
- Scheduler only runs while the app/computer is on. On startup it catches up on missed checks. This limit is documented.

**Charts**
- PNG + SVG per chart. Every chart shows title, units, source, licence attribution line, and data release date. Text alternative (alt text + data table CSV) is exported with it.
- Accessible: colour contrast, no colour-only encoding, readable at Substack width.
- No wording implying government endorsement.

**Narratives**
- Generated by the local model from stored data only. Stored data and model output are untrusted.
- **Number check (blocking):** every number in the narrative must be extracted and matched to a stored value or a stated derivation from stored values (e.g. a YoY % computed by the app), within a defined rounding rule. Any unmatched number rejects the narrative. Rejected text is never shown as publishable.
- Fixed AI disclosure line on every narrative: drafted by a local language model, figures machine-checked against the data, reviewed by the author.
- Mandatory caveats the generator must include or the check appends: revisions where applicable; "scenario, not forecast" for energy projections (later phase).
- **Human approval gate:** nothing exports until the author approves via the UI after a checklist: (a) claims are supported by the chart, (b) no causal claims the data cannot show, (c) caveats present, (d) attribution correct. Rejections are logged.

**Web UI (local review and export console)**
- Browse datasets and fetch history, preview charts, view narrative drafts with number-check results highlighted, run the checklist, approve or reject, trigger export. Binds to localhost only.

**Export (publish package)**
`outputs/<dataset-id>/<YYYY-MM-DD>/` contains: chart PNG + SVG, alt text, data CSV of plotted values, `narrative.md` (with AI disclosure), `sources.md` (source, identifier, release date, licence statement, attribution), and a manifest with fetch id, model name, prompt hash and check results.
- Required attribution text per source: OGL-Canada statement where applicable, StatCan acknowledgement under the StatCan Open Licence, Bank of Canada terms (to be read in full; currently unverified).
- Export refuses if the narrative is unapproved or failed the number check.

## Code style
Type-hinted, small pure functions at the parse and check boundaries, no I/O in them. Example:

```python
@dataclass(frozen=True)
class Observation:
    dataset_id: str
    period: date
    value: Decimal | None  # None = missing/suppressed; never imputed
    status: Status  # ok | missing | suppressed | estimated | revised


def parse_valet_series(payload: dict, dataset: Dataset) -> list[Observation]:
    """Pure: raw Valet JSON -> observations. Raises ParseError on unexpected shape."""
```
Conventions: `snake_case`, ruff defaults, `Decimal` for stored values, explicit units on every dataset, errors raised rather than swallowed. To be refined after slice 1 and recorded in CLAUDE.md.

## Testing strategy
- pytest. Tests written before behaviour (CLAUDE.md).
- Unit: parsers (including suppressed/missing values, scale factors, revisions), change-only loading, number extractor and matcher, attribution builder.
- Data (dbt): one current row per series and period; status is one of the five allowed values; a value is present whenever status is `ok`; derivations (YoY) checked against known inputs.
- Integration: fetch -> store -> chart -> narrative -> check -> export, using saved fixtures and a fake Ollama client. No live services in the suite.
- Number-check adversarial tests: invented figures, off-by-rounding, wrong units, numbers embedded in prose ("a quarter", "doubled"), and prompt-injection text inside stored metadata.
- Chart tests: required attribution and release-date text present; SVG/PNG produced; alt text non-empty.
- Live smoke test: a separate manual command (not part of `pytest`) for confirming real endpoints.

## Boundaries
**Always**
- Cite source, licence statement and release date on every chart and narrative.
- Block narratives that fail the number check. Treat fetched data and model output as untrusted.
- Failing test first. Verify library/API usage against official docs.
- Keep raw data unchanged and separate from cleaned data.

**Ask first**
- New data sources or dependencies; changes to schema or storage format.
- Anything sending data to an external service (including any hosted LLM).
- Steps not reversible by `git revert`.
- Committing data (raw or cleaned) to the repo.

**Never**
- Invent, estimate or present unsourced figures.
- Scrape disallowed pages or ignore source terms; fetch automatically from CMHC's own website or portal.
- Commit secrets. Weaken, skip or delete tests to pass a build.
- Publish or export unapproved or check-failed text.

## Success criteria (slice 1)
1. `uv run pytest` passes using fixtures only, with no network access.
2. `refresh` stores CPI and BoC policy rate; raw files kept unchanged; each fetch records source, identifier, release date, licence and units.
3. A re-fetch containing a revised value keeps both versions; the chart uses the latest and the manifest notes the revision.
4. Chart exports as PNG + SVG with source, licence line and release date visible, plus alt text and data CSV.
5. A narrative containing any number not traceable to stored data is rejected in tests, and the UI shows it as failed.
6. Export is impossible without passing the number check and the human approval step.
7. Export includes the AI disclosure and `sources.md`.
8. The scheduler runs a daily check, skips unchanged StatCan tables, and catches up after downtime.
9. A fresh clone follows the README and reproduces the outputs (given Ollama installed locally).
10. `dbt build` passes on the saved sample data, on a laptop and in CI.
11. A refresh that changes one existing value adds exactly one row.

## Open questions
1. StatCan WDS limits and the Bank of Canada terms were read on 2026-11-23 and 2026-12-05 (see `docs/sources.md`). The WDS limit is 50 requests per second for the server and 25 per second per IP; no per-request data-point number is published. Still open: the Valet endpoint documentation page, and the parts of the WDS guide that could not be read word for word.
2. Hardware assumption (16GB+ Apple Silicon) and the default Ollama model are to be confirmed by testing.
3. Exact rounding and derivation rules for the number checker (e.g. 2.9 vs 3%, "about a third").
4. Whether outputs are committed on approval or manually by the author. Default: manual commit.
5. Whether the daily scheduler needs a separate `serve` mode or runs inside the web app process. Default: inside the web app.
6. CPI slice-1 series selection (all-items Canada only, or add a core measure).
7. Whether the Bank's exchange-rate and bond-yield series are the Bank's own content or third-party content that needs separate permission (Bank terms, section 2.3). Settle in T21 before any live fetch.
8. Which series to chart from each slice-2 StatCan table (14-10-0287-01, 36-10-0434-01, 17-10-0009-01). Settle with the author in T25 to T27.
9. Which Statistics Canada housing table and series to chart. Settle with the author in T29.
