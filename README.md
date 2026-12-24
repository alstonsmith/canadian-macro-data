# Canadian public data explorer

Pulls public Canadian government data, keeps every revision, and produces sourced charts.
It is also a working example of analytics engineering: raw data loaded unchanged, then modelled
into tested and documented tables.

This project is built by AI and with AI at its core.

## What works today
- Downloads the Bank of Canada policy rate and stores it in SQLite.
- Keeps each raw download unchanged, and sets aside responses that fail to parse.
- Keeps earlier values when the source revises them.
- Builds a chart and publish package from Python (there is no command for it yet).

## How it fits together
```mermaid
flowchart LR
  A[Government APIs] --> B[Fetch and validate] --> C[(SQLite: every revision)]
  C --> D[Charts and export]
  C -. planned .-> E[dbt models on DuckDB] -. planned .-> D
```

## Run it
Needs Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).

    uv sync
    uv run python -m canadian_macro refresh --source boc
    uv run pytest

## Design decisions
- **Raw files are never edited**, so a stored number can be traced to the download it came from.
- **Numbers are stored as exact decimals**, because later text is checked against them.
- **Revisions are kept**, so you can see what the source reported at an earlier date.

## Planned
More Bank of Canada series, Statistics Canada tables, dbt models, and short written summaries that
are machine-checked against the data and approved by a person. See `tasks/todo.md`.

## Data sources
Terms and limits for each source are recorded in `docs/sources.md`.
