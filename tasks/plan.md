# Implementation Plan: Canadian public data explorer, slice 1

Source: `SPEC.md` (approved). Task ledger: `tasks/todo.md`. Scope: StatCan CPI 18-10-0004-01 + Bank of Canada policy rate, end to end. Extended on 2026-12-05 with four more Bank of Canada series (USD/CAD, 2-, 5- and 10-year yields), three more StatCan tables, and a CMHC step (revised 2026-12-24 to use Statistics Canada tables); see Phases 2b and 6. Extended on 2026-12-24 with an analytics engineering refactor (approved by the author): one observations table, change-only loading, dbt models on DuckDB and automated checks. Later phases extend this plan in place.

## Overview
Build one thin vertical pipeline first (fetch -> store -> chart -> narrative -> number check -> approve -> export), starting with the Bank of Canada series because it is the simplest source. Then add StatCan CPI, the revision handling, the local-model narrative, the review UI and the scheduler. Each task leaves the repo working, with fixtures-only tests.

## Architecture decisions
- **Pure parsers, I/O at the edges.** `sources/*` parse into `Observation` objects with no storage, so they are testable from saved fixtures.
- **Fetch client with a shared cache and throttle** used by every source, so rate-limit behaviour is built once.
- **Revisions are append-only and change-only.** A fetch inserts rows only for new or changed values and closes the rows they replace. History is captured at load time.
- **Number checker is a standalone module** with no dependency on the model. It is tested adversarially before the model is wired in.
- **Export gate is enforced in code, not in the UI.** The export function refuses unapproved or check-failed narratives.
- **Ollama behind a small client interface,** so tests use a fake and the model name is config.
- **Derived figures (YoY %) are defined once, in dbt marts,** and the chart, export and checker read them from there.
- **Python loads, dbt models.** Fetching, validation and loading stay in Python; staging and marts are SQL.

## Dependency graph
```
scaffold -> catalog + schema -> fetch client -> BoC parser -> store -> chart -> export (no narrative)
                                         \-> StatCan parser -> store (+ revisions) -> YoY derivation
one table -> change-only loading -> StatCan revisions -> dbt staging -> marts -> charts, export, checker
number checker -> narrative (Ollama) -> approval gate -> export (full) -> web UI -> scheduler -> README
```

## Task list
See `tasks/todo.md` for the ledger with acceptance criteria. Summary:

**Order from 2026-12-24** (the phases below group tasks by topic; this is the order to work in):
1. T37 (T28 is done)
2. T30, T31, then T32 (author writes it) alongside T33
3. T21, T22, T23, Checkpoints B and F
4. T8, T9, T10, T24, Checkpoint C
5. T34, T35, T36, Checkpoint H
6. T12 to T16, Checkpoint D
7. T17 to T20, Checkpoint E
8. T25 to T27, T29, Checkpoint G

### Phase 2a: Storage refactor and automated checks (added 2026-12-24)
- T30 Automated checks on GitHub
- T31 One observations table (schema version 2)
- T32 Change-only loading (author writes, Claude reviews)
- T33 A shared shape for sources
- T37 README for the current state

### Phase 3b: Modelling with dbt and DuckDB (added 2026-12-24)
- T34 Setup and staging models
- T35 Marts, data tests and documentation (replaces T11)
- T36 Charts and exports read from marts
- Checkpoint H

### Phase 0: Gates (before code)
- T0 Resolve source terms: confirm StatCan WDS limits and Bank of Canada terms of use (read-only research, notes in `docs/`).

### Phase 1: Foundation + first source
- T1 Scaffold project, tooling and CI-free test setup (needs dependency sign-off)
- T2 Dataset catalog and SQLite schema
- T3 HTTP fetch client: throttle, cache, backoff
- T4 BoC Valet parser and fetch for the policy rate
- T5 Store raw files and observations (BoC end to end via CLI `refresh`)
- Checkpoint A

### Phase 2: Charts and export skeleton
- T6 Line chart builder: PNG + SVG, attribution, release date, alt text
- T7 Publish package export without narrative (sources.md, CSV, manifest)
- Checkpoint B

### Phase 2b: More Bank of Canada series (added 2026-12-05)
- T21 Catalog entries and sources notes for USD/CAD and the 2-, 5- and 10-year yields (one dataset each)
- T22 `refresh --source boc` covers every Bank dataset; `--dataset` picks one
- T23 `export --dataset` command; all four packages build from fixtures
- Checkpoint F

### Phase 3: StatCan CPI
- T8 StatCan full-table CSV parser (scale factors, status flags, suppressed values)
- T9 StatCan fetch via WDS/CSV with release-schedule check
- T10 Revision handling: append-only, latest-vs-prior
- T11 replaced by T35
- T24 StatCan Open Licence notices in the catalog and `sources.md` (added 2026-12-05)
- Checkpoint C

### Phase 4: Narrative and checks
- T12 Number extractor and matcher
- T13 Adversarial number-check tests and injection cases
- T14 Prompt builder and Ollama client (fake in tests)
- T15 Narrative pipeline: generate, check, store result, AI disclosure
- T16 Approval gate and checklist in the export path
- Checkpoint D

### Phase 5: UI, scheduler, docs
- T17 Web UI: dataset list, chart preview, narrative with check results
- T18 Web UI: checklist, approve/reject, export trigger
- T19 Scheduler: daily check with catch-up
- T20 README, licence, `.gitignore`, fill in CLAUDE.md commands and conventions
- Checkpoint E: success criteria 1-9 from SPEC

### Phase 6: More StatCan tables and CMHC (added 2026-12-05)
- T25 Labour force 14-10-0287-01
- T26 GDP by industry 36-10-0434-01 (revisions)
- T27 Population estimates 17-10-0009-01
- T28 CMHC terms review (done 2026-12-24; no request will be sent)
- T29 CMHC housing starts from Statistics Canada open tables
- Checkpoint G

## Risks and mitigations
| Risk | Impact | Mitigation |
|---|---|---|
| A loading bug silently loses or duplicates history | High | T32 starts from failing tests, runs in one transaction, and is reviewed |
| DuckDB cannot read the SQLite data as assumed | Med | T34 checks the official documentation and tries it before any model is written |
| StatCan WDS limits unknown | Med | T0 before any live fetch; conservative throttle default |
| BoC terms unread | Med | T0; attribution text finalised only after reading |
| Local model ignores numbers or invents them | High | Blocking number checker; human gate; checker tested before model wiring |
| Prompt injection via stored metadata | Med | Pass data as quoted data; adversarial tests in T13 |
| Number matching too strict or too loose | Med | Explicit rounding rules decided in T12; test both directions |
| Scheduler only runs while Mac is on | Low | Catch-up on startup; documented |
| 16GB model quality uncertain | Med | Model is config; manual smoke test in T14 |
| New dependencies need sign-off | Low | T1 lists them and pauses for approval |
| Exchange-rate or yield series are third-party content | Med | T21 checks the Bank's terms (section 2.3) before any live fetch; stops for the author if unclear |
| StatCan notices do not match the licence | Med | T24 uses the licence's required wording; the author checks it against the page |
| CMHC website terms and data licence conflict | Med | Collect CMHC figures only from Statistics Canada open tables; never automate CMHC's own site (T29) |
| StatCan table ids in `DATA_SOURCES.md` are unconfirmed (table pages returned 403) | Low | T25 to T27 confirm each table through the WDS metadata before building |

## Parallelization
T33, T21 to T23 and T8 to T9 do not wait for T32. After T5, T6 and T8-T9 are independent. T12-T13 (checker) can run before or alongside Phase 3. Everything else is sequential.

## Open questions (from SPEC, to settle at the named task)
- Rounding and derivation rules for the checker (T12)
- CPI series selection: all-items Canada only, or add a core measure (T8)
- Where the scheduler runs (default: inside the web app, T19)
- Whether outputs are committed on approval or by hand (default: by hand, T18)
- Whether the exchange-rate and yield series are the Bank's own content (T21)
- Which series to chart from each new StatCan table (T25 to T27)
- Which Statistics Canada housing table and series to chart (T29)
- How DuckDB reads the SQLite data, and whether that needs a download at test time (T34)
