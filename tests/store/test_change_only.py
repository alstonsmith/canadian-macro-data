"""Change-only loading (T32). The rules are in SPEC.md, "Revisions (change-only loading)".

A row is added only when a period is new, or its value or status changed. The row it replaces is
closed: ``is_current`` becomes 0 and ``valid_to_fetch_id`` records the fetch that replaced it.
"""

import dataclasses
import sqlite3
from collections.abc import Iterator, Sequence
from datetime import UTC, date, datetime
from decimal import Decimal
from itertools import count
from pathlib import Path

import pytest

from canadian_macro.catalog import Dataset, get_dataset
from canadian_macro.sources.types import Observation, Status
from canadian_macro.store.db import connect, init_db
from canadian_macro.store.ingest import IngestResult, ingest_observations

DATASET = get_dataset("boc_policy_rate")
D1, D2, D3, D4 = (date(2026, 11, day) for day in (9, 10, 11, 12))

# A period and its value (None means missing), optionally with a status.
Row = tuple[date, str | None] | tuple[date, str | None, Status]
BASE: list[Row] = [(D1, "2.50"), (D2, "2.50"), (D3, None)]


@pytest.fixture
def conn(tmp_path: Path) -> Iterator[sqlite3.Connection]:
    connection = connect(tmp_path / "test.sqlite")
    init_db(connection)
    yield connection
    connection.close()


_downloads = count(1)


def _load(
    conn: sqlite3.Connection, rows: Sequence[Row], dataset: Dataset = DATASET
) -> IngestResult:
    """Load ``rows`` as one download. Every call gets a new hash, so none is skipped as unchanged."""
    observations = []
    for row in rows:
        period, text = row[0], row[1]
        status = row[2] if len(row) == 3 else (Status.MISSING if text is None else Status.OK)
        value = None if text is None else Decimal(text)
        observations.append(Observation(dataset.id, period, value, status))
    return ingest_observations(
        conn,
        dataset,
        observations,
        raw_path=Path("unused.json"),
        content_hash=f"hash-{next(_downloads)}",
        release_date=D4,
        fetched_at=datetime(2026, 11, 13, tzinfo=UTC),
    )


def _history(
    conn: sqlite3.Connection, period: date, dataset: Dataset = DATASET
) -> list[tuple[str | None, str, int, int, int | None]]:
    """Every row for a period, oldest first: value, status, is_current, fetch id, valid_to."""
    rows = conn.execute(
        "SELECT value, status, is_current, fetch_id, valid_to_fetch_id "
        "FROM core_data_raw_extracts WHERE dataset_id = ? AND period = ? ORDER BY fetch_id",
        (dataset.id, period.isoformat()),
    )
    return [tuple(row) for row in rows]


def _count(conn: sqlite3.Connection, table: str = "core_data_raw_extracts") -> int:
    return int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


def test_first_load_adds_every_row(conn: sqlite3.Connection) -> None:
    result = _load(conn, BASE)

    assert result.rows_added == 3
    assert _history(conn, D1) == [("2.50", "ok", 1, result.fetch_id, None)]
    assert _history(conn, D3) == [(None, "missing", 1, result.fetch_id, None)]


def test_identical_values_add_no_rows_but_the_download_is_logged(
    conn: sqlite3.Connection,
) -> None:
    first = _load(conn, BASE)
    second = _load(conn, BASE)

    assert second.rows_added == 0
    assert not second.skipped
    assert second.fetch_id is not None
    assert _count(conn) == 3
    assert _count(conn, "core_data_fetch_log") == 2
    assert _history(conn, D1) == [("2.50", "ok", 1, first.fetch_id, None)]


def test_one_revision_adds_one_row_and_closes_one(conn: sqlite3.Connection) -> None:
    first = _load(conn, BASE)
    second = _load(conn, [(D1, "2.50"), (D2, "2.25"), (D3, None)])

    assert second.rows_added == 1
    assert _count(conn) == 4
    assert _history(conn, D2) == [
        ("2.50", "ok", 0, first.fetch_id, second.fetch_id),
        ("2.25", "ok", 1, second.fetch_id, None),
    ]
    assert _history(conn, D1) == [("2.50", "ok", 1, first.fetch_id, None)]


def test_a_new_period_adds_one_row(conn: sqlite3.Connection) -> None:
    _load(conn, BASE)
    second = _load(conn, [*BASE, (D4, "2.25")])

    assert second.rows_added == 1
    assert _history(conn, D4) == [("2.25", "ok", 1, second.fetch_id, None)]


@pytest.mark.parametrize(("before", "after"), [(None, "2.25"), ("2.25", None)])
def test_a_change_to_or_from_missing_counts(
    conn: sqlite3.Connection, before: str | None, after: str | None
) -> None:
    _load(conn, [(D1, before)])
    second = _load(conn, [(D1, after)])

    assert second.rows_added == 1
    assert [(row[0], row[2]) for row in _history(conn, D1)] == [(before, 0), (after, 1)]


def test_a_status_only_change_counts(conn: sqlite3.Connection) -> None:
    _load(conn, [(D1, "2.50")])
    second = _load(conn, [(D1, "2.50", Status.REVISED)])

    assert second.rows_added == 1
    assert [(row[1], row[2]) for row in _history(conn, D1)] == [("ok", 0), ("revised", 1)]


def test_values_are_compared_as_exact_text(conn: sqlite3.Connection) -> None:
    _load(conn, [(D1, "2.50")])
    second = _load(conn, [(D1, "2.5")])

    assert second.rows_added == 1


def test_a_value_that_changes_back_is_a_new_row(conn: sqlite3.Connection) -> None:
    first = _load(conn, [(D1, "2.50")])
    second = _load(conn, [(D1, "2.75")])
    third = _load(conn, [(D1, "2.50")])

    assert third.rows_added == 1
    assert _history(conn, D1) == [
        ("2.50", "ok", 0, first.fetch_id, second.fetch_id),
        ("2.75", "ok", 0, second.fetch_id, third.fetch_id),
        ("2.50", "ok", 1, third.fetch_id, None),
    ]


def test_a_period_that_disappears_stays_current(conn: sqlite3.Connection) -> None:
    first = _load(conn, BASE)
    second = _load(conn, [(D1, "2.50")])

    assert second.rows_added == 0
    assert _history(conn, D2) == [("2.50", "ok", 1, first.fetch_id, None)]


def test_another_datasets_rows_are_left_alone(conn: sqlite3.Connection) -> None:
    # Same series identifier on purpose: only the dataset id tells the two apart.
    other = dataclasses.replace(DATASET, id="another_dataset")
    first = _load(conn, [(D1, "2.50")])
    second = _load(conn, [(D1, "9.99")], other)

    assert second.rows_added == 1
    assert _history(conn, D1) == [("2.50", "ok", 1, first.fetch_id, None)]


def test_duplicate_periods_fail_and_write_nothing(conn: sqlite3.Connection) -> None:
    _load(conn, [(D1, "2.50")])

    with pytest.raises(sqlite3.IntegrityError):
        _load(conn, [(D1, "2.75"), (D2, "2.75"), (D2, "3.00")])

    assert _count(conn) == 1
    assert _count(conn, "core_data_fetch_log") == 1
    assert [(row[0], row[2]) for row in _history(conn, D1)] == [("2.50", 1)]


def test_a_failed_load_does_not_stop_the_next_one(conn: sqlite3.Connection) -> None:
    # Catches leftovers, such as a temporary table that the failed load left filled.
    with pytest.raises(sqlite3.IntegrityError):
        _load(conn, [(D1, "2.50"), (D1, "2.75")])

    assert _load(conn, BASE).rows_added == 3
