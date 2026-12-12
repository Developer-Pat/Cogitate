"""The local/-citation gate, exercised — and the real tree asserted against it.

WHY THIS TEST EXISTS
--------------------
`check_local_references.py` is a GATE: a rule the product owner took on 2026-12-12
— nothing under the repository's `local/` directory is tracked, and no tracked
file may cite a path inside it, dev notes included. The gate exists because the
convention drifted before it was enforced (~110 citations across ~85 files the
day it was ruled).

A gate whose rule is never exercised has one failure mode that matters — it keeps
reporting clean after the shape it was written for changes, or after it starts
flagging shapes it was always meant to leave alone (URL routes, `~/.local/bin`,
the provider vocabulary, model ids). So both halves are pinned here, from a data
file, for the same reason the path gate's samples live outside the scanned tree:
a sample inside a .py or .md file is flagged by the rule it tests.

The last test runs the gate over the real tree: what the commit hook runs and what
the suite runs cannot disagree.
"""

from __future__ import annotations

import sys

import pytest

from app.core.config import Paths  # noqa: E402

sys.path.insert(0, str(Paths.root / "scripts" / "core"))

import check_local_references as gate  # noqa: E402

_SAMPLES = Paths.root / "backend" / "tests" / "meta" / "local_reference_samples.txt"


def _cases() -> list[tuple[bool, str, str]]:
    cases: list[tuple[bool, str, str]] = []
    for raw in _SAMPLES.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        verdict, code, why = (part.strip() for part in line.split("::", 2))
        cases.append((verdict == "flag", code, why))
    return cases


_CASES = _cases()


def test_the_samples_say_something():
    """A rule exercised against an empty file passes for the wrong reason."""
    assert len(_CASES) >= 10
    assert any(flag for flag, _, _ in _CASES), "no sample expects a flag"
    assert any(not flag for flag, _, _ in _CASES), "no sample expects to pass"


@pytest.mark.parametrize("expected,code,why", _CASES, ids=[c[2][:40] for c in _CASES])
def test_the_local_reference_rule(expected: bool, code: str, why: str):
    got = bool(gate.LOCAL_REFERENCE.search(code))
    assert got is expected, f"{why}\n  expected flag={expected}, got flag={got}\n  line: {code}"


def test_a_new_citation_outside_the_baseline_fails(tmp_path, monkeypatch):
    """The gate's job: a file NOT in the baseline cannot start citing local/."""
    fresh = tmp_path / "module.py"
    fresh.write_text('"""Design: local/token-limits/study.md §3."""\n', encoding="utf-8")
    monkeypatch.setattr(gate, "tracked_files", lambda root: ["module.py"])

    found = gate.scan(tmp_path)
    assert "module.py" in found, "the reader did not see the citation"


def test_the_samples_are_not_scanned_as_tracked_text():
    """The premise of where the samples live."""
    assert not str(_SAMPLES.relative_to(Paths.root)).startswith("backend/tests/meta/x")
    assert gate.SAMPLE_DIRS and _SAMPLES.parent.match("meta")
    assert _SAMPLES.suffix != ".py"


def test_the_tree_has_no_citation_outside_the_baseline():
    """The gate the commit hook runs, over the tree as committed."""
    found = gate.scan(Paths.root)
    unknown = set(found) - gate.baseline(Paths.root)
    details = [
        f"{rel}:{number}: {line}"
        for rel in sorted(unknown)
        for number, line in found[rel]
    ]
    assert unknown == set(), "new local/ citations:\n  " + "\n  ".join(details[:10])
