# Task ledger: slice 1

One commit per task. Tick when done. Failing test first. Fixtures only, no live network in tests.

## Phase 0: Gates
- [x] **T0 Source terms research** (XS, docs only)
  - Acceptance: `docs/sources.md` records StatCan WDS request limits and the Bank of Canada terms of use with URLs and read date; attribution text drafted.
  - Verify: manual read of the notes; any item still unconfirmed is marked unverified.
  - Files: `docs/sources.md`

## Phase 1: Foundation + first source
- [x] **T1 Scaffold and tooling** (S) *Ask first: lists dependencies for sign-off*
  - Acceptance: `pyproject.toml` with approved deps and pins; package skeleton; `pytest`, `ruff`, `mypy` run clean on an empty smoke test; `.gitignore` covers `data/`.
  - Verify: `uv sync && uv run pytest && uv run ruff check . && uv run mypy src`
  - Files: `pyproject.toml`, `src/canadian_macro/__init__.py`, `tests/test_smoke.py`, `.gitignore`
- [x] **T2 Catalog and schema** (M) *Ask first: schema*
  - Acceptance: dataset registry in code for CPI and BoC rate (id, source, identifier, units, scale, licence, attribution; no `dataset` table); SQLite CORE schema (`core_data_fetch_log`, `core_data_raw_extracts`, `core_narrative`) created idempotently; helper that idempotently creates a safe per-series `raw_data_*` table; `value_num` and `is_current` columns per SPEC data model. Populating them is T5/T10.
  - Verify: `uv run pytest tests/store tests/test_catalog.py`
  - Files: `catalog.py`, `store/schema.py`, `store/db.py`, 2 test files (`tests/test_catalog.py`, `tests/store/test_db.py`)
  - Depends: T1
- [x] **T3 Fetch client** (M)
  - Acceptance: throttled, cached on disk, retry with backoff; cache hit makes no network call; failures raise clear errors. Tested with a mock transport.
  - Verify: `uv run pytest tests/test_fetch_client.py`
  - Files: `sources/client.py`, `tests/test_fetch_client.py`
  - Depends: T1
- [x] **T4 BoC Valet parser** (S)
  - Acceptance: fixture of the policy-rate response parses to `Observation`s; adds the `Status` enum (`ok`, `missing`, `suppressed`, `estimated`, `revised`, per SPEC); null, absent and empty/whitespace-only string values become `value=None` with status `missing`; a non-empty non-decimal value or a malformed shape (non-dict payload, missing/invalid `observations`, unparseable date, absent series key) raises `ParseError`. One test per case.
  - Verify: `uv run pytest tests/sources/test_boc.py`
  - Files: `sources/boc.py`, `sources/types.py` (shared `Observation`, `Status`, `ParseError`), `tests/sources/test_boc.py`, `tests/fixtures/boc_policy_rate.json`
  - Depends: T2, T3
- [x] **T5 Store + `refresh` for BoC** (M)
  - Acceptance: `refresh --source boc` saves the raw file unchanged, records a fetch (hash, time, release date), writes `core_data_raw_extracts` (with `value_num`) and builds the per-series `raw_data_*` tables, keeping `is_current` correct; re-running with identical data adds no duplicates.
  - Verify: `uv run pytest tests/store tests/test_cli_refresh.py`
  - Files: `store/ingest.py`, `__main__.py`, 2 test files
  - Depends: T4
- [x] **Checkpoint A:** tests pass; BoC rate stored from fixtures; raw file byte-identical; review with human.

## Phase 2: Charts and export skeleton
- [x] **T6 Line chart builder** (M)
  - Acceptance: PNG + SVG output; title, units, source, licence line, release date visible; no endorsement wording; alt text non-empty; colour-independent encoding.
  - Verify: `uv run pytest tests/charts`; open the files and check by eye.
  - Files: `charts/line.py`, `charts/alt_text.py`, tests
  - Depends: T5
- [x] **T7 Export package without narrative** (M)
  - Acceptance: writes `outputs/<id>/<date>/` with chart files, alt text, data CSV, `sources.md`, manifest (fetch id, release date).
  - Verify: `uv run pytest tests/export`
  - Files: `export/package.py`, `export/sources_md.py`, tests
  - Depends: T6
- [ ] **Checkpoint B:** BoC chart package exports from fixtures; review with human.

## Phase 2a: Storage refactor and automated checks (added 2026-12-24; see the work order in `tasks/plan.md`)
- [x] **T30 Automated checks on GitHub** (S)
  - Acceptance: a GitHub Actions workflow runs tests, lint, format check and strict type check on every push and pull request, installing from `uv.lock`. No live data calls and no secrets.
  - Verify: the run passes on GitHub.
  - Files: `.github/workflows/ci.yml`
  - Depends: none
- [x] **T31 One observations table** (M) *Schema change approved by the author on 2026-12-24*
  - Acceptance: the `raw_data_*` tables and their helpers are removed; `core_data_raw_extracts` gains `valid_to_fetch_id`; schema version becomes 2; a version-1 database is refused with a message saying to move it aside (no automatic migration, nothing deleted). Loading behaves as before, and fills `valid_to_fetch_id` when it supersedes a row. Tests that covered only the removed tables are removed, as the author approved with the removal.
  - Verify: `uv run pytest`
  - Files: `store/schema.py`, `store/db.py`, `store/ingest.py`, tests
  - Depends: T7
- [ ] **T32 Change-only loading** (M) *The author writes the function; Claude writes the failing tests and reviews*
  - Acceptance: follows SPEC "Revisions (change-only loading)". The signature of `ingest_observations` stays the same. Tests: a first load adds every row; identical values add none; one revision adds one row and closes one; a new period adds one row; a change to or from missing counts; a status-only change counts; a value that changes back is a new row; a period that disappears stays current; duplicate periods in one download fail and write nothing.
  - Verify: `uv run pytest tests/store tests/test_cli_refresh.py tests/export`
  - Files: `store/ingest.py`, `tests/store/test_change_only.py`
  - Depends: T31
- [ ] **T33 A shared shape for sources** (M)
  - Acceptance: each source provides fetch, parse and release date in one shape, and `refresh` runs them the same way and calls `ingest_observations`. BoC behaviour is unchanged.
  - Verify: `uv run pytest tests/test_cli_refresh.py tests/sources`
  - Files: `sources/`, `__main__.py`, tests
  - Depends: T31
- [x] **T37 README for the current state** (S)
  - Acceptance: README says what works today, what is planned, how to run it and why the main design choices were made.
  - Verify: read it against the code.
  - Files: `README.md`
  - Depends: T7

## Phase 2b: More Bank of Canada series (added 2026-12-05; SPEC "Slice 1b")
- [ ] **T21 Catalog entries and sources for four more BoC series** (M) *New data sources: approved by the author on 2026-12-05*
  - Acceptance: catalog has `boc_usd_cad` (`FXUSDCAD`), `boc_yield_2y` (`BD.CDN.2YR.DQ.YLD`), `boc_yield_5y` (`BD.CDN.5YR.DQ.YLD`), `boc_yield_10y` (`BD.CDN.10YR.DQ.YLD`), each with units, daily frequency and attribution. `docs/sources.md` records the exact series label and description from the live Valet response and says whether each series is the Bank's own content or third-party content (Bank terms, section 2.3); if that cannot be decided, it is marked UNVERIFIED and the task stops for the author. One saved sample response per series, each from a single throttled live request.
  - Verify: `uv run pytest tests/test_catalog.py tests/sources/test_boc.py`
  - Files: `catalog.py`, `docs/sources.md`, `tests/fixtures/boc_*.json`, tests
  - Depends: T7
- [ ] **T22 Refresh any Bank of Canada dataset** (M)
  - Acceptance: `refresh --source boc` refreshes every Bank of Canada dataset in the catalog, one request each, throttled; `--dataset <id>` refreshes just one. A response that fails to parse is quarantined for that dataset only and does not stop the others; the exit code is non-zero if any dataset failed. Re-running with identical data adds nothing.
  - Verify: `uv run pytest tests/test_cli_refresh.py`
  - Files: `__main__.py`, tests
  - Depends: T21, T33
- [ ] **T23 Export command for every Bank of Canada dataset** (S)
  - Acceptance: `export --dataset <id>` calls `export_package` and prints the output folder. All four new packages build from fixtures; USD/CAD units read "Canadian dollars per US dollar" and yields read "percent"; chart and alt text handle a long daily series.
  - Verify: `uv run pytest tests/export tests/test_cli_export.py`; open one chart and check by eye.
  - Files: `__main__.py`, `export/package.py` only if a fix is needed, tests
  - Depends: T22
- [ ] **Checkpoint F:** all five Bank of Canada series refresh, chart and export from fixtures; review with human.

## Phase 3: StatCan CPI
- [ ] **T8 StatCan CSV parser** (M)
  - Acceptance: fixture parse handles scale factor, status flags, suppressed/missing values (NULL, never imputed), units; selects the agreed CPI series.
  - Verify: `uv run pytest tests/sources/test_statcan.py`
  - Files: `sources/statcan.py`, test, fixture
  - Depends: T2
- [ ] **T9 StatCan fetch + release-schedule check** (M)
  - Acceptance: downloads the full-table CSV via the client; consults the release-schedule JSON to skip unchanged tables; raw zip stored unchanged. Fixtures only.
  - Verify: `uv run pytest tests/sources/test_statcan_fetch.py`
  - Files: `sources/statcan_fetch.py`, `sources/schedule.py`, test, fixtures
  - Depends: T3, T8, T5
- [ ] **T10 Revision handling** (M)
  - Acceptance: a second fetch with a changed value keeps both; "current" query returns the latest; manifest notes revisions.
  - Verify: `uv run pytest tests/store/test_revisions.py`
  - Files: `store/revisions.py`, `store/ingest.py`, test
  - Depends: T9, T32
  - Narrowed 2026-12-24: T32 does the storage, so this task covers StatCan revisions and the manifest note.
- T11 YoY derivation: replaced by T35 on 2026-12-24, so it is not built in Python.
- [ ] **T24 StatCan Open Licence notices** (S) *Added 2026-12-05 after reading the licence page (modified 2025-07-10)*
  - Acceptance: the CPI catalog attribution and `LICENCE_STATEMENTS["statcan-open-licence"]` use the notices the licence requires. For unchanged data: "Source: Statistics Canada, <product>, <reference date>. Reproduced and distributed on an "as is" basis with the permission of Statistics Canada." For charts and derived values such as year-over-year change: "Adapted from Statistics Canada, <product>, <reference date>. This does not constitute an endorsement by Statistics Canada of this product." Exporting the CPI dataset no longer raises. The task records how the reference date is filled in, and the author checks the wording against the licence page.
  - Verify: `uv run pytest tests/test_catalog.py tests/export`
  - Files: `catalog.py`, `export/sources_md.py`, `docs/sources.md`, tests
  - Depends: T7, T8
- [ ] **Checkpoint C:** CPI and BoC both refresh, chart and export from fixtures; review with human.

## Phase 3b: Modelling with dbt and DuckDB (added 2026-12-24)
- [ ] **T34 dbt and DuckDB setup, with staging models** (M) *New dependencies approved by the author on 2026-12-24*
  - Acceptance: official documentation checked first, including how DuckDB reads SQLite and whether that needs a download at test time; findings recorded in `docs/`. A dbt project in `transform/` builds staging models from the SQLite data, with exact decimals. `catalog.py` supplies dataset details.
  - Verify: `uv run dbt build` on a database made from saved sample data.
  - Files: `pyproject.toml`, `transform/`, `docs/`
  - Depends: T10
- [ ] **T35 Marts, data tests and documentation** (M)
  - Acceptance: marts for each charted series; year-over-year change defined here only, with missing months giving no value; dbt tests from SPEC "Testing strategy"; every model and column described; CI runs `dbt build`.
  - Verify: `uv run dbt build`
  - Files: `transform/`, `.github/workflows/ci.yml`
  - Depends: T30, T34
- [ ] **T36 Charts and exports read from marts** (M)
  - Acceptance: the export package takes its values from the marts and is otherwise unchanged.
  - Verify: `uv run pytest tests/export tests/charts`
  - Files: `export/package.py`, tests
  - Depends: T35
- [ ] **Checkpoint H:** models, data tests and documentation reviewed with the author.

## Phase 4: Narrative and checks
- [ ] **T12 Number extractor and matcher** (M)
  - Acceptance: extracts numbers, percents, and words like "doubled" or "a quarter" from text; matches to mart values under written rounding rules; any miss returns a failure with the offending text. Rules recorded in `docs/`.
  - Verify: `uv run pytest tests/narrative/test_checker.py`
  - Files: `narrative/checker.py`, test, `docs/number-check-rules.md`
  - Depends: T35
- [ ] **T13 Adversarial checker tests** (S)
  - Acceptance: invented figures, wrong units, off-by-rounding, wrong period, and injected instructions in metadata all fail as expected.
  - Verify: `uv run pytest tests/narrative/test_checker_adversarial.py`
  - Files: test file, fixtures
  - Depends: T12
- [ ] **T14 Prompt builder + Ollama client** (M) *Ask first: sends data to a local service only*
  - Acceptance: stored data goes in as quoted untrusted data; model name from config; a fake client is used in tests; one manual smoke command runs against local Ollama and is not part of `pytest`.
  - Verify: `uv run pytest tests/narrative/test_prompt.py tests/narrative/test_client.py`
  - Files: `narrative/prompt.py`, `narrative/ollama.py`, tests
  - Depends: T1
- [ ] **T15 Narrative pipeline** (M)
  - Acceptance: generate -> check -> store with model name, prompt hash and result; failed text is stored as rejected and never marked publishable; AI disclosure line added; required caveats present.
  - Verify: `uv run pytest tests/narrative/test_pipeline.py`
  - Files: `narrative/pipeline.py`, test
  - Depends: T13, T14
- [ ] **T16 Approval gate in export** (S)
  - Acceptance: export raises on unapproved or check-failed narrative; checklist (4 items) must be recorded; rejections logged; export includes `narrative.md` and the manifest check results.
  - Verify: `uv run pytest tests/export/test_gate.py`
  - Files: `export/package.py`, `narrative/approval.py`, test
  - Depends: T7, T15
- [ ] **Checkpoint D:** full CLI flow works with a fake model; gate cannot be bypassed in tests; review with human.

## Phase 5: UI, scheduler, docs
- [ ] **T17 Web UI: review** (M)
  - Acceptance: localhost-only FastAPI app lists datasets and fetch history, shows chart preview and narrative with failed numbers highlighted.
  - Verify: `uv run pytest tests/web`; run the app and check by eye.
  - Files: `web/app.py`, 2 templates, tests
  - Depends: T16
- [ ] **T18 Web UI: approve and export** (M)
  - Acceptance: checklist form, approve/reject, export button calling the gated export; shows the output path.
  - Verify: `uv run pytest tests/web`; run through the flow once in a browser.
  - Files: `web/app.py`, templates, tests
  - Depends: T17
- [ ] **T19 Scheduler** (M)
  - Acceptance: daily job in the app process; skips unchanged StatCan tables; catches up after downtime; logs each run. Time is injected in tests.
  - Verify: `uv run pytest tests/test_scheduler.py`
  - Files: `scheduler.py`, `web/app.py`, test
  - Depends: T9
- [ ] **T20 Docs and repo hygiene** (S)
  - Acceptance: README extended from T37 (Ollama setup, limits, architecture diagram, model documentation), MIT `LICENSE`, CLAUDE.md commands and conventions filled in with the real values, SPEC status updated.
  - Verify: follow the README on a clean checkout.
  - Files: `README.md`, `LICENSE`, `CLAUDE.md`
  - Depends: T18, T19
- [ ] **Checkpoint E:** all SPEC success criteria 1-11 verified; ready for `/review`.

## Phase 6: More StatCan tables and CMHC (added 2026-12-05; SPEC "Slice 2")
- [ ] **T25 Labour force, table 14-10-0287-01** (M)
  - Acceptance: table title, frequency and units are confirmed through the WDS metadata and saved as a fixture (the table page itself returned 403). Candidate series are listed to the author, who picks which to chart before any code is written. Catalog entry, parse, store, chart and export work from fixtures through the CPI code path.
  - Verify: `uv run pytest tests/sources/test_statcan.py tests/export`
  - Files: `catalog.py`, fixture, tests, `docs/sources.md`
  - Depends: T10, T24, T35 (each also adds its dbt models and tests)
- [ ] **T26 GDP by industry, table 36-10-0434-01** (M)
  - Acceptance: same steps as T25. A fixture with a revised value shows both versions are kept and the chart uses the latest (GDP is revised often).
  - Verify: `uv run pytest tests/sources/test_statcan.py tests/store/test_revisions.py`
  - Files: `catalog.py`, fixture, tests, `docs/sources.md`
  - Depends: T10, T24, T35 (each also adds its dbt models and tests)
- [ ] **T27 Population estimates, table 17-10-0009-01** (M)
  - Acceptance: same steps as T25, for a quarterly table.
  - Verify: `uv run pytest tests/sources/test_statcan.py tests/export`
  - Files: `catalog.py`, fixture, tests, `docs/sources.md`
  - Depends: T10, T24, T35 (each also adds its dbt models and tests)
- [x] **T28 CMHC terms review** (XS, docs only) *Changed 2026-12-24: was a permission request; the author judged the use cases covered and will not send one*
  - Acceptance: `docs/sources.md` records the data licence, the website terms, their conflict, what neither addresses, and the decision.
  - Verify: manual read.
  - Files: `docs/sources.md`
  - Depends: none
- [ ] **T29 CMHC housing starts from Statistics Canada open tables** (M) *New data source approved by the author on 2026-12-24*
  - Acceptance: the table's metadata, licence and publisher are confirmed through the WDS and saved as a fixture. Candidate series are listed to the author, who picks before code is written. The attribution text satisfies both Statistics Canada's notice and CMHC's source line, checked by the author. Parse, store, chart and export work from fixtures through the CPI code path, with dbt models and tests. Nothing is fetched from a CMHC website.
  - Verify: `uv run pytest tests/sources/test_statcan.py tests/export`
  - Files: `catalog.py`, fixture, tests, `docs/sources.md`
  - Depends: T10, T24, T35
- [ ] **Checkpoint G:** the three StatCan tables refresh, chart and export from fixtures; CMHC housing starts refresh, chart and export from fixtures; review with human.
