#!/usr/bin/env python3
"""
Atlas Validation Check — wiki/atlas integrity gate.

Validates the atlases (wiki/atlas/ — ui + api) against the codebase and their own
link conventions. Runs standalone (exit 1 on any failure) and is wired into
the sweep (scripts/core/sweep) as a docs check.

Checks:
  1. Frontmatter completeness — every doc has title/type/path/confidence/updated
  2. Stale-name scan — no references to removed features/pages
     (removal records exempt: the marker must be in the title or the opening
     banner, not merely somewhere in the prose)
  3. Wikilink resolution — every [[link]] resolves (exact -> dir index ->
     recursive name search -> .html, mirroring the wiki API)
  4. Codebase sync — every doc `path:` frontmatter exists in the repo AND names
     code, never a wiki page (`path:` is the page's subject, not a wikilink)
  5. Mermaid fence balance — every ```mermaid has a closing fence
  6. Verification — a page claiming `confidence: high` carries `verified: YYYY-MM-DD`
     (a warning until its area is enforced, a failure after)

Usage:
    python3 scripts/core/check_atlas_validation.py
    python3 scripts/core/check_atlas_validation.py --quiet   # only failures
"""

import argparse
import os
import re
import sys
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
WIKI_ROOT = REPO_ROOT / "wiki"
ATLAS_ROOT = WIKI_ROOT / "atlas"

# `verified:` is the date a page was CHECKED against the code or the running
# surface — distinct from `updated:`, which means "last edited". A page claiming
# `confidence: high` without one is unverified. Areas are added to the enforced
# tuple below once a batch has visited every page in them; until then the gap is
# reported as a warning, because absence is the honest "never checked".
# THE PREFIXES ARE WIKI-ROOT-RELATIVE (`iter_docs` yields paths with the `wiki/`
# already stripped): a `wiki/help/` entry matches nothing and enforces nothing.
VERIFIED_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VERIFIED_ENFORCED_AREAS: tuple[str, ...] = (
    "help/",
    "atlas/ui/stores/",
    "atlas/ui/hooks/",
)

# Doc types whose subject is a code unit — `path:` must name it. Index types
# (atlas-index, wiki-index) index wiki pages and carry none; prose types
# (dev-note, atlas-docs, atlas-reference…) describe no single unit.
PATH_REQUIRED_TYPES: frozenset[str] = frozenset({
    "atlas-api", "atlas-architecture", "atlas-component", "atlas-hook",
    "atlas-page", "atlas-service", "atlas-store", "atlas-messaging",
    "atlas-entity",
})

# Removed features/pages that docs must not reference (unless a removal record)
STALE_PATTERNS = [
    r"Performance\s+page",
    r"Statistics\s+page",
    r"AgentDiscovery",
    r"AgentVersions",
    r"ComponentTest",
    r"Boris",
]

# Phrases that mark a doc as a REMOVAL RECORD (intentionally names removed items)
REMOVAL_MARKERS = [
    "REMOVED", "Removed 2026-08-01", "removed during the legacy-name cleanup",
    "DELETED 2026-08-01", "was REMOVED", "were REMOVED", "removed from LogViewer",
    "field was REMOVED", "Field removed (2026-08-01)", "was removed (2026-08-01)",
]

# Legacy API identifiers that are documented as-is (real field names in code)
LEGACY_IDENTIFIERS = [
    "borisSystemLogs", "boris_system_logs", "boris-system", "boris_system.log",
]


def _parse_frontmatter(text: str) -> dict:
    """Minimal frontmatter extractor (mirrors backend wiki router)."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return {}
    fm: dict = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            key, _, val = line.partition(":")
            fm[key.strip()] = val.strip().strip('"\'"')
    return fm


def iter_docs():
    """Yield (rel_path_from_wiki_root, content) for every .md under wiki/, excluding README.md files are included (they are index docs)."""
    for root, dirs, files in os.walk(WIKI_ROOT):
        for f in sorted(files):
            if not f.endswith(".md"):
                continue
            path = Path(root) / f
            rel = path.relative_to(WIKI_ROOT).as_posix()
            with open(path, encoding="utf-8", errors="replace") as fh:
                content = fh.read()
            yield rel, content


def resolve_wikilink(target: str) -> bool:
    """Mirror the backend get_wiki_page resolution: exact -> dir index -> recursive -> .html."""
    clean = target.strip()
    if (WIKI_ROOT / f"{clean}.md").exists() or (WIKI_ROOT / f"{clean}.html").exists():
        return True
    _dir = WIKI_ROOT / clean
    if (WIKI_ROOT / clean / "index.md").exists() or (WIKI_ROOT / clean / "README.md").exists():
        return True
    if _dir.is_dir():
        # descriptive index files (e.g. "Pages Index.md") — type-based
        for _md in sorted(_dir.glob("*.md")):
            try:
                _fm = _parse_frontmatter(_md.read_text(encoding="utf-8"))
                if _fm.get("type", "").endswith("-index"):
                    return True
            except Exception:
                continue
    for md in WIKI_ROOT.rglob(f"{clean}.md"):
        if md.stem == clean.split("/")[-1]:
            return True
    for h in WIKI_ROOT.rglob(f"{clean}.html"):
        if h.stem == clean.split("/")[-1]:
            return True
    return False


def check_frontmatter(issues, quiet):
    base = ["title:", "type:", "confidence:", "updated:"]
    count = 0
    for rel, content in iter_docs():
        if not rel.startswith("atlas/"):
            continue
        m = re.search(r"^type:\s*(\S+)", content, re.MULTILINE)
        doc_type = (m.group(1) if m else "").strip()
        # `path:` names the page's subject, so only the types whose subject is a
        # code unit carry it. An index page indexes wiki pages; it has no code.
        required = base + (["path:"] if doc_type in PATH_REQUIRED_TYPES else [])
        missing = [k for k in required if k not in content]
        if missing:
            count += 1
            issues.append(f"  [{rel}] frontmatter missing: {missing}")
            continue
        # api-atlas pages additionally carry tags (Obsidian testbed)
        if rel.startswith("atlas/api/") and "tags:" not in content:
            count += 1
            issues.append(f"  [{rel}] frontmatter missing: tags:")
            continue
    return count


def _is_removal_record(content: str) -> bool:
    """A removal record SAYS it is one, in its title or its opening banner.

    The old test was `"REMOVED" in content` — any page that used the word in
    prose silently skipped the stale-name and codebase-sync checks. The record
    class is narrower: the marker belongs in the frontmatter title or in the
    first lines the reader sees.
    """
    fm = _parse_frontmatter(content)
    title = (fm.get("title") or "").upper()
    if "REMOVED" in title or "DELETED" in title:
        return True
    head = "\n".join(content.splitlines()[:14])
    return any(m in head for m in REMOVAL_MARKERS)


def check_stale_names(issues, quiet):
    count = 0
    for rel, content in iter_docs():
        if _is_removal_record(content):
            continue  # removal record — intentional
        if re.search(r"Documented exception", content, re.IGNORECASE):
            continue
        # scrub legacy API identifiers that are documented as-is
        c = content
        for ident in LEGACY_IDENTIFIERS:
            c = c.replace(ident, "X")
        hits = [p for p in STALE_PATTERNS if re.search(p, c, re.IGNORECASE)]
        if hits:
            count += 1
            issues.append(f"  [{rel}] stale refs: {hits}")
    return count


def check_wikilinks(issues, quiet):
    link_re = re.compile(r"\[\[([^\]]+)\]\]")
    total = 0
    broken = []
    for rel, content in iter_docs():
        # Remove inline-code spans (`` `...` ``) and fenced code blocks — those hold
        # intentional syntax examples like `[[entity-name]]`, not real links.
        stripped = re.sub(r"```.*?```", "", content, flags=re.DOTALL)
        stripped = re.sub(r"`[^`]*`", "", stripped)
        for m in link_re.finditer(stripped):
            target = m.group(1).strip()
            total += 1
            t = target.split("|")[0].split("#")[0].strip()
            if not t:
                continue
            if not resolve_wikilink(t):
                broken.append((rel, t))
    if broken:
        for rel, t in broken:
            issues.append(f"  [{rel}] broken wikilink: [[{t}]]")
    return len(broken)


def check_sync(issues, quiet):
    """Every doc's `path:` must exist in the repo and name code, not a wiki page.

    A `path:` that resolves inside `wiki/` is a wikilink in the wrong field: the
    staleness rule reads `path:` as "the code this page describes", so a page
    pointing at itself (or at another page) is measured against nothing.
    Removal records are exempt — they name the deleted file on purpose.
    """
    count = 0
    for rel, content in iter_docs():
        if _is_removal_record(content):
            continue
        m = re.search(r"^path:\s*(.+)$", content, re.MULTILINE)
        if not m:
            continue
        src = m.group(1).strip().strip("`")
        # Multi-path frontmatter: "path: a + b + c" — segments share a base
        paths = [s.strip() for s in src.split("+")]
        # Resolve each segment against candidate roots (repo root, frontend/src, backend)
        candidate_roots = [REPO_ROOT, REPO_ROOT / "frontend/src", REPO_ROOT / "backend"]
        missing_segments = []
        wiki_segments = []
        for seg in paths:
            if not seg:
                continue
            hit = None
            for root in candidate_roots:
                candidates = [root / seg]
                if not seg.endswith((".ts", ".tsx", ".py", ".js", ".jsx")):
                    candidates += [root / (seg + ".tsx"), root / (seg + ".ts"), root / (seg + ".py")]
                hit = next((p for p in candidates if p.exists()), None)
                if hit is not None:
                    break
            if hit is None:
                missing_segments.append(seg)
            elif hit == WIKI_ROOT or WIKI_ROOT in hit.parents:
                wiki_segments.append(seg)
        if missing_segments:
            count += 1
            issues.append(f"  [{rel}] path segment(s) not found: {missing_segments} (in: {src})")
        if wiki_segments:
            count += 1
            issues.append(f"  [{rel}] path names a wiki page, not code: {wiki_segments} (in: {src})")
    return count


def check_mermaid(issues, quiet):
    count = 0
    for rel, content in iter_docs():
        lines = content.split("\n")
        opens = sum(1 for l in lines if l.strip() == "```mermaid")
        if opens == 0:
            continue
        closes = sum(1 for l in lines if l.strip() == "```")
        # Each mermaid block has one open + one close; closes must be >= opens.
        if closes < opens:
            count += 1
            issues.append(f"  [{rel}] unbalanced mermaid fences (opens={opens}, closes={closes})")
    return count


def check_verified(issues, quiet, docs=None):
    """A page claiming `confidence: high` must carry `verified: YYYY-MM-DD`.

    Returns (failures, warnings). A missing value is a failure in an ENFORCED
    area and a warning anywhere else — absence is the honest "nobody checked
    this yet", and the count is always printed. A malformed value is always a
    failure, because a claim that cannot be read is not a date at all.
    """
    failures = 0
    warnings = 0
    for rel, content in (iter_docs() if docs is None else docs):
        fm = _parse_frontmatter(content)
        if (fm.get("confidence") or "").strip().lower() != "high":
            continue
        raw = (fm.get("verified") or "").strip()
        if not raw:
            if any(rel.startswith(area) for area in VERIFIED_ENFORCED_AREAS):
                failures += 1
                issues.append(f"  [{rel}] claims confidence: high with no verified: (area enforced)")
            else:
                warnings += 1
                if not quiet:
                    issues.append(f"  [{rel}] unverified: claims confidence: high with no verified:")
            continue
        if not VERIFIED_DATE_RE.match(raw) or not _is_iso_date(raw):
            failures += 1
            issues.append(f"  [{rel}] verified: {raw!r} is not a YYYY-MM-DD date")
    return failures, warnings


def _is_iso_date(raw: str) -> bool:
    try:
        date.fromisoformat(raw)
    except ValueError:
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description="UI Atlas validation gate")
    parser.add_argument("--quiet", action="store_true", help="only print failures")
    parser.add_argument(
        "--list-unverified",
        action="store_true",
        help="print one line per page claiming high with no verified: (the census is the full list)",
    )
    args = parser.parse_args()

    issues = []
    detail = args.list_unverified and not args.quiet
    verified_failures, verified_warnings = check_verified(issues, quiet=not detail)
    results = [
        ("Frontmatter", check_frontmatter(issues, args.quiet)),
        ("Stale names", check_stale_names(issues, args.quiet)),
        ("Wikilinks", check_wikilinks(issues, args.quiet)),
        ("Codebase sync", check_sync(issues, args.quiet)),
        ("Mermaid fences", check_mermaid(issues, args.quiet)),
        ("Verified", verified_failures),
    ]

    print("ATLAS VALIDATION")
    print("================")
    for label, count in results:
        status = "OK" if count == 0 else f"FAIL ({count})"
        print(f"  {label:16s} {status}")
    if verified_warnings:
        print(
            f"  {'unverified':16s} {verified_warnings} page(s) claim confidence: high "
            f"with no verified: — not enforced yet"
        )

    if issues:
        print("\nISSUES:")
        for issue in issues:
            print(issue)

    total = sum(c for _, c in results)
    verdict = "ALL PASS" if total == 0 else f"{total} issue(s)"
    if verified_warnings:
        verdict += f" — {verified_warnings} unverified page(s), warn only"
    print(f"\n  RESULT: {verdict}")
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
