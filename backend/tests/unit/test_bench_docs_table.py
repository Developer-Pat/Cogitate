"""The bench dev note's constants and its job table are pinned to the code.

`wiki/dev-notes/the-bench.md` states thresholds a reader plans a paid run against — the goal's
length cap, the fresh-fetch window, the goal-matching window, the reader's fetch cap — and lists
the gate keys a fixture's `budget` may carry. Numbers and lists copied into prose drift silently:
a constant moves and the page keeps advertising the old one, a job is added and the page's table
still says "three". This test reads the page and fails naming the row or the job at fault.

It reads the SOURCE tree through the locator, the same way `test_budget_docs_table.py` reads its
note — never by counting `..` climbs.
"""

from __future__ import annotations

import ast
import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest

from app.core.config import Paths
from app.domain.agents import assignments
from app.domain.tools.builtin import jina_reader_handler

NOTE = Path(str(Paths.root)) / "wiki" / "dev-notes" / "the-bench.md"
DRIVER = Path(str(Paths.root)) / "scripts" / "bench" / "run_bench.py"
JOBS_DIR = Path(str(Paths.root)) / "scripts" / "bench" / "jobs"


def _load_driver() -> types.ModuleType:
    """The bench driver, loaded from its file — it is a script, not an installed module."""
    spec = importlib.util.spec_from_file_location("_bench_run_bench_pinned_by_the_note", DRIVER)
    assert spec is not None and spec.loader is not None, f"cannot load the bench driver at {DRIVER}"
    module = importlib.util.module_from_spec(spec)
    # A dataclass in the loaded module looks itself up in sys.modules — register it first.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _rows(text: str) -> dict[str, str]:
    """A page's tables as {first cell: whole row}, headers and separators skipped."""
    rows: dict[str, str] = {}
    for line in text.splitlines():
        if not line.startswith("| "):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or cells[0].lower() in ("what", "key", "job", "") or set(cells[0]) <= {"-"}:
            continue
        rows[cells[0]] = line
    return rows


def _table_keys(text: str, header_start: str) -> set[str]:
    """The backticked first-cell keys of the table whose header starts with `header_start`."""
    keys: set[str] = set()
    inside = False
    for line in text.splitlines():
        if line.startswith(header_start):
            inside = True
            continue
        if not inside:
            continue
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells or set(cells[0]) <= {"-"}:
            continue
        if cells[0].startswith("`") and cells[0].endswith("`"):
            keys.add(cells[0].strip("`"))
    return keys


@pytest.fixture(scope="module")
def note() -> str:
    assert NOTE.exists(), f"the bench note moved — this test reads it by path: {NOTE}"
    return NOTE.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def table(note: str) -> dict[str, str]:
    rows = _rows(note)
    assert rows, "the note has no tables"
    return rows


def _assert_row(table: dict[str, str], label: str, *values: str) -> None:
    assert label in table, f"the note's table has no `{label}` row — the reader loses that number"
    for value in values:
        assert value in table[label], f"`{label}`: the note says {table[label]!r}, the code says {value!r}"


def test_the_constants_are_the_ones_the_code_holds(table):
    driver = _load_driver()
    _assert_row(table, "The goal's length cap", f"{assignments.GOAL_LIMIT} characters")
    _assert_row(table, "The fresh-fetch window", f"{assignments.FRESH_FETCH_MINUTES} minutes")
    _assert_row(table, "The goal-matching window", f"{driver.MATCH_PREFIX} characters")
    _assert_row(
        table, "The reader's fetch cap", f"{jina_reader_handler.DEFAULT_MAX_CHARS:,} characters"
    )


def test_the_budget_table_names_every_key_the_driver_reads(note: str):
    """A gate the driver reads must be on the page; a ceiling the page names must be read."""
    tree = ast.parse(DRIVER.read_text(encoding="utf-8"))
    read: set[str] = set()
    for node in ast.walk(tree):
        if not (isinstance(node, ast.FunctionDef) and node.name == "budget_verdict"):
            continue
        for sub in ast.walk(node):
            if (
                isinstance(sub, ast.Call)
                and isinstance(sub.func, ast.Attribute)
                and sub.func.attr == "get"
                and isinstance(sub.func.value, ast.Name)
                and sub.func.value.id == "budget"
                and sub.args
                and isinstance(sub.args[0], ast.Constant)
                and isinstance(sub.args[0].value, str)
            ):
                read.add(sub.args[0].value)
    assert read, f"budget_verdict reads no budget key — the parse missed it in {DRIVER}"
    named = _table_keys(note, "| key | sits on | kind |")
    missing = read - named
    extra = named - read
    assert not missing, f"the note's budget table omits key(s) budget_verdict reads: {sorted(missing)}"
    assert not extra, f"the note's budget table names key(s) budget_verdict does not read: {sorted(extra)}"


def test_the_set_table_names_every_job_fixture_and_no_other(note: str):
    fixtures = {
        json.loads(path.read_text(encoding="utf-8"))["id"] for path in JOBS_DIR.glob("*.json")
    }
    assert fixtures, f"no job fixtures in {JOBS_DIR} — the driver refuses an empty set"
    named = _table_keys(note, "| job | axis |")
    missing = fixtures - named
    extra = named - fixtures
    assert not missing, f"the note's set table omits job fixture(s): {sorted(missing)}"
    assert not extra, f"the note's set table names job(s) with no fixture: {sorted(extra)}"
