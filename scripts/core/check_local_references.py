#!/usr/bin/env python3
"""Gate: the tracked tree never names the untracked `local/` working notes.

THE RULING (2026-12-12, the product owner's): nothing under the repository's
`local/` directory is tracked, and no TRACKED file may cite a path inside it —
not a code comment, not a test docstring, not a wiki dev note. `local/` is the
author's scratch space: session plans, studies, roadmaps, issue drafts. A
citation of it in the shipped tree points a reader at a file their clone does
not have, and it hands an agent working in the repository knowledge that is not
part of the product.

Why a gate rather than a style note: `local/` is the author's scratch space and
the convention already existed — it simply drifted, because a rule with no
checker is a wish. The shipped tree must hold on its own.

WHAT IT FLAGS
    a bare `local/` token starting a path: `local/token-limits/study.md`,
    `local/studies/…`, `local/issues/…`. The pattern requires the token to START
    a path (not preceded by a word character, `/`, `.` or `~`), so it leaves
    alone:

    * URL routes — `/api/v1/providers/local/occupancy` (the Local LLM tab)
    * the user's runtime bin — `~/.local/bin`
    * vocabulary and literals — `local/cloud`, `local/self-hosted`, a model id
      such as `local/x.gguf`

    and it skips the files whose JOB is to name the directory: the ignore rule
    (`.gitignore`), the uninstall exclusion list (`cogitate.sh`), this gate and
    its wiring, the commit-citation classifier, and the generated catalog that
    quotes it. Keep that list short — a file that merely CITES a note is a
    violation like any other.

THE BASELINE (absent)
    `scripts/core/local_reference_baseline.txt` was the staging list the gate
    landed with: while it exists, the gate fails only on a file OUTSIDE it, so a
    partial burn-down cannot grow. The backlog has been burned down and the file
    is deleted, so the gate now holds the WHOLE tree — any citation, anywhere,
    fails it. Reintroduce a baseline only to stage a known regression; the
    mechanism (and the "BASELINE NOW CLEAN" report) stays in the code.

Usage: python3 scripts/core/check_local_references.py [--dump-baseline] [-v]
Exit 1 when a tracked file names `local/` (an optional baseline can stage a
known remainder; none is staged today).
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BASELINE = Path(__file__).with_name("local_reference_baseline.txt")

# A repo-relative citation of the untracked directory. See the docstring for the
# three shapes this deliberately leaves alone.
LOCAL_REFERENCE = re.compile(
    r"(?<![\w./~-])local/(?!cloud\b|self-hosted\b|x\.gguf\b|zz-model\b)"
)

# The files that legitimately name the directory: the ones that DEFINE the rule
# or WIRE it into a gate necessarily spell the token. Keep this list short — a
# file that merely CITES a note belongs in the baseline instead.
RULE_HOLDERS = {
    ".gitignore",                                        # the ignore rule
    "cogitate.sh",                                       # the uninstall exclusion list
    "scripts/core/check_local_references.py",            # this gate
    "scripts/core/check_commit_references.py",           # classifies the prefix in commit messages
    "scripts/testing/precommit_path_checks.py",          # the hook that runs it
    "scripts/testing/verify_flat_tree.sh",               # the gate list
    "wiki/docs/script-catalog.md",                       # generated: quotes this gate
    "backend/tests/unit/test_local_reference_rules.py",  # the test of this gate
}

# Files that exist to carry counter-examples: scanning them would flag the
# samples the test uses to prove the rule fires.
SAMPLE_DIRS = ("backend/tests/meta/",)

BINARY_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".db", ".woff", ".woff2"}


def tracked_files(root: Path) -> list[str]:
    out = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True).stdout
    return out.splitlines()


def hits_in(text: str) -> list[tuple[int, str]]:
    """(line number, line) for every citation in `text`."""
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        if LOCAL_REFERENCE.search(line):
            found.append((number, line.strip()[:160]))
    return found


def scan(root: Path = PROJECT_ROOT, files: list[str] | None = None) -> dict[str, list[tuple[int, str]]]:
    """Every tracked file whose text cites `local/`, keyed by repo-relative path.

    `files` is the test seam: the suite drives a synthetic tree through the same
    reader instead of copying the gate's logic into a test.
    """
    found: dict[str, list[tuple[int, str]]] = {}
    for rel in files if files is not None else tracked_files(root):
        if rel in RULE_HOLDERS or rel.startswith(SAMPLE_DIRS):
            continue
        if Path(rel).suffix.lower() in BINARY_SUFFIXES:
            continue
        path = root / rel
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        lines = hits_in(text)
        if lines:
            found[rel] = lines
    return found


def baseline(root: Path = PROJECT_ROOT) -> set[str]:
    if not BASELINE.exists():
        return set()
    return {
        line.strip()
        for line in BASELINE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }


def main(argv: list[str]) -> int:
    if "--dump-baseline" in argv:
        found = scan()
        for rel in sorted(found):
            print(rel)
        return 0

    verbose = "-v" in argv or "--verbose" in argv
    quiet = "--quiet" in argv  # the pre-commit caller: silent unless it fails
    found = scan()
    known = baseline()
    new = sorted(set(found) - known)
    cleaned = sorted(known - set(found))

    total_lines = sum(len(v) for v in found.values())
    if not quiet:
        print(f"local/ citations: {total_lines} line(s) in {len(found)} file(s); "
              f"baseline: {len(known)} file(s)")

    if cleaned and not quiet:
        print(f"\nBASELINE NOW CLEAN ({len(cleaned)}) — remove from "
              f"{BASELINE.relative_to(PROJECT_ROOT)}:")
        for rel in cleaned:
            print(f"  {rel}")

    if not new:
        if not quiet:
            print("\nRESULT: CLEAN (no citation outside the baseline)")
        return 0

    print(f"\nNEW CITATIONS ({len(new)} file(s) not in the baseline):")
    for rel in new:
        for number, line in found[rel]:
            print(f"  {rel}:{number}: {line}")
    print(
        "\nThe tracked tree never names the untracked `local/` directory. Describe the"
        "\nthing the note said, or cite a tracked home (the code, the test, the check)."
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
