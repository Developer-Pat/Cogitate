"""The UI-atlas validation gate — frontmatter, stale names, wikilinks and codebase sync.

The atlas validation (scripts/core/check_atlas_validation.py) verifies:
  - frontmatter completeness (atlas docs)
  - stale-name scan (no removed-feature refs, removal records exempt)
  - wikilink resolution (exact -> dir index -> recursive -> html)
  - codebase sync (every doc path: exists)
  - mermaid fence balance
  - verification: a page claiming `confidence: high` carries `verified: YYYY-MM-DD`

Runs independently (pytest backend/tests/test_atlas_validation.py) and as
part of the full sweep (sweep backend/full includes the same check).
"""
import importlib.util
import subprocess
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]  # path-ok: locates the SOURCE tree to read source files; only DATA follows the installation root
VALIDATOR = REPO_ROOT / "scripts" / "core" / "check_atlas_validation.py"


def test_atlas_validation_passes():
    """The UI Atlas must pass all validation checks."""
    result = subprocess.run(
        ["python3", str(VALIDATOR)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, (
        f"Atlas validation failed (rc={result.returncode})\n"
        f"{result.stdout[-2000:]}\n{result.stderr[-1000:]}"
    )


# ---------------------------------------------------------------------------
# Verification: `verified:` is the date a page was CHECKED, separate from
# `updated:` (when it was last edited). A `high` claim without one is unverified
# — a warning until the page's area is enforced, then a failure.
# ---------------------------------------------------------------------------
def _load_validator():
    spec = importlib.util.spec_from_file_location("cogitate_atlas_validator_under_test", VALIDATOR)
    assert spec and spec.loader, f"cannot load {VALIDATOR}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _page(rel: str, *, confidence: str = "high", verified: str | None = None):
    lines = ["title: A page", f"confidence: {confidence}"]
    if verified is not None:
        lines.append(f"verified: {verified}")
    return (rel, "---\n" + "\n".join(lines) + "\n---\n\nbody\n")


def test_a_removal_record_is_named_in_its_banner_not_its_prose():
    """The exemption used to be a substring test: any page using the word
    "REMOVED" in prose silently skipped the stale-name and sync checks."""
    validator = _load_validator()
    prose_only = (
        "---\ntitle: X\nconfidence: high\n---\n# X\n\nNormal page.\n\n"
        + "\n".join(f"line {i}" for i in range(20))
        + "\n\nThe tool was REMOVED in 2026-08.\n"
    )
    assert validator._is_removal_record(prose_only) is False

    banner = "---\ntitle: X\nconfidence: high\n---\n# X\n\n> **REMOVED.** kept as a record.\n"
    assert validator._is_removal_record(banner) is True

    titled = "---\ntitle: Old Server (REMOVED)\nconfidence: high\n---\n# Old Server\n"
    assert validator._is_removal_record(titled) is True


def test_a_high_claim_with_no_verification_warns():
    """Outside an enforced area the gap is a WARNING — absence is the honest state.

    `help/` is enforced (a batch finished it), so this pins the unenforced path on
    an area no batch has claimed yet.
    """
    validator = _load_validator()
    issues: list[str] = []
    failures, warnings = validator.check_verified(
        issues, quiet=False, docs=[_page("atlas/ui/components/Unvisited.md")]
    )
    assert (failures, warnings) == (0, 1)
    assert "atlas/ui/components/Unvisited.md" in issues[0]
    assert "verified" in issues[0]


def test_medium_and_stub_claims_need_no_verification():
    validator = _load_validator()
    issues: list[str] = []
    docs = [_page("help/a.md", confidence="medium"), _page("atlas/ui/b.md", confidence="stub")]
    assert validator.check_verified(issues, quiet=False, docs=docs) == (0, 0)
    assert issues == []


def test_a_verified_high_claim_is_clean():
    validator = _load_validator()
    issues: list[str] = []
    docs = [_page("help/a.md", verified="2026-11-27"), _page("atlas/ui/b.md", verified="2026-01-05")]
    assert validator.check_verified(issues, quiet=False, docs=docs) == (0, 0)
    assert issues == []


def test_the_enforced_prefixes_name_real_wiki_areas():
    """A prefix that cannot match enforces NOTHING, and says so nowhere.

    `iter_docs()` yields paths with the `wiki/` already stripped, so an entry
    like `wiki/help/` matched no page and left the area on the warning path
    while reading as enforced. Pin both the form and the target.
    """
    validator = _load_validator()
    assert validator.VERIFIED_ENFORCED_AREAS, "no area is enforced"
    for area in validator.VERIFIED_ENFORCED_AREAS:
        assert not area.startswith("wiki/"), (
            f"{area!r} is not wiki-root-relative — it can never match a page"
        )
        assert (validator.WIKI_ROOT / area).is_dir(), f"{area!r} is not a directory under wiki/"


def test_an_enforced_area_turns_the_gap_into_a_failure(monkeypatch):
    validator = _load_validator()
    monkeypatch.setattr(validator, "VERIFIED_ENFORCED_AREAS", ("help/",))
    issues: list[str] = []
    docs = [_page("help/a.md"), _page("atlas/ui/b.md")]
    failures, warnings = validator.check_verified(issues, quiet=False, docs=docs)
    assert (failures, warnings) == (1, 1)


def test_a_malformed_verification_is_a_failure_anywhere():
    validator = _load_validator()
    issues: list[str] = []
    docs = [_page("atlas/ui/b.md", verified="yesterday"), _page("help/a.md", verified="2026-01-05")]
    failures, warnings = validator.check_verified(issues, quiet=False, docs=docs)
    assert (failures, warnings) == (1, 0)
    assert "atlas/ui/b.md" in issues[0]


def test_quiet_keeps_the_count_and_drops_the_per_page_lines():
    validator = _load_validator()
    issues: list[str] = []
    docs = [_page("atlas/ui/pages/a.md"), _page("atlas/ui/pages/b.md")]
    failures, warnings = validator.check_verified(issues, quiet=True, docs=docs)
    assert (failures, warnings) == (0, 2)
    assert issues == []


def test_the_gate_goes_red_once_an_area_is_enforced(monkeypatch):
    """The WIRING, not just the check: a failure must reach main()'s exit code."""
    validator = _load_validator()
    monkeypatch.setattr(validator, "VERIFIED_ENFORCED_AREAS", ("help/",))
    # The real wiki is clean in help/ (every page verified), so the wiring is
    # proved on a supplied page through the SAME path main() takes — not on a
    # page the corpus happens to be missing a date for.
    monkeypatch.setattr(validator, "iter_docs", lambda: iter([_page("help/never-checked.md")]))
    monkeypatch.setattr("sys.argv", ["check_atlas_validation.py", "--quiet"])
    assert validator.main() != 0
