#!/usr/bin/env python3
"""API atlas claim check — the mount-aware differ (D4/B4).

The API atlas (`wiki/atlas/api/**`) states endpoints in two shapes: absolute
(`/api/v1/agents`) and relative to the router's own mount (`/agents/{agent_id}`).
Neither is checkable by the atlas validator, which validates a page's `path:`
file and never a claim — so a row naming a route that never existed passes every
gate. This script is the differ that closes that gap.

It reads the live routes out of the app itself (`app.routes`, no server and no
database), derives each page's mount from the router module the page names
(`path:`, and the include in `backend/app/api/v1/router.py`), and classifies
every `| method | path |` row:

  exact       the row equals a live route
  via mount   the router module's effective prefix + the row is a live route
  suffix      a live route ends with the row, but no derived mount produces it —
              UNVERIFIED, reported (an unchecked mount is where the next false
              claim hides)
  FALSE       no live route serves it under any mount

FAIL is reserved for FALSE: the atlas may be incomplete without being wrong.
Omitting live endpoints is reported per page (the B4 "pages that omit endpoints"
list), never failed — completeness is a batch's job, truth is the gate's.

Usage:
    python3 scripts/core/check_api_atlas.py
    python3 scripts/core/check_api_atlas.py --quiet      # only failures
    python3 scripts/core/check_api_atlas.py --routes a.json   # reuse a dump
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND = REPO_ROOT / "backend"
ATLAS_API = REPO_ROOT / "wiki" / "atlas" / "api"
ROUTER_FILE = BACKEND / "app" / "api" / "v1" / "router.py"

_METHODS = "GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS|WS|WEBSOCKET"
ROW_RE = re.compile(rf"^\|\s*`?({_METHODS})`?\s*\|")
PATH_CELL_RE = re.compile(rf"^\|\s*`?({_METHODS})`?\s*\|\s*`?([^|`]+?)`?\s*\|")
# The other shape the atlas uses: `### GET /api/v1/...` heading rows. A page
# that states endpoints only this way used to yield zero claims, and a page
# with zero claims was skipped by the omission pass — "0 omitted" was silence.
HEADING_RE = re.compile(rf"^#{{2,6}}\s*`?({_METHODS})`?\s+`?(/[^\s`|]+)")
IMPORT_RE = re.compile(r"^from\s+([\w.]+)\s+import\s+(\w+)(?:\s+as\s+(\w+))?", re.MULTILINE)
INCLUDE_RE = re.compile(r"router\.include_router\(\s*(\w+)\s*(?:,\s*prefix\s*=\s*\"([^\"]*)\")?")
PREFIX_RE = re.compile(r"^\s*(\w+)\s*=\s*APIRouter\((.*?)\)", re.MULTILINE | re.DOTALL)
INCLUDE_PREFIX_RE = re.compile(r"prefix\s*=\s*\"([^\"]*)\"")

DUMP_CODE = (
    "import json\n"
    "from app.main import app\n"
    # The SCHEMA is the HTTP authority: fastapi 0.166 keeps an included router as ONE\n"
    # `_IncludedRouter` entry with no `.methods` and no `.path`, so a walk of\n"
    # `app.routes` finds only the top-level handful and every real claim reads FALSE.\n"
    "out = set()\n"
    "for path, ops in app.openapi().get('paths', {}).items():\n"
    "    out |= {(method.upper(), path) for method in ops}\n"
    # ...and the TREE is the rest: WebSocket routes are not in the schema, and a route\n"
    # declared `include_in_schema=False` is missing from it. An `_IncludedRouter`\n"
    # carries the ABSOLUTE prefix in `include_context.prefix` while its children keep\n"
    # mount-relative paths, so the deepest context is the prefix to prepend.\n"
    "def walk(routes, prefix):\n"
    "    for r in routes:\n"
    "        path = getattr(r, 'path', None)\n"
    "        if path:\n"
    "            if 'WebSocket' in type(r).__name__:\n"
    "                out.add(('WS', prefix + path))\n"
    "            for method in (getattr(r, 'methods', None) or ()):\n"
    "                out.add((method.upper(), prefix + path))\n"
    "        sub = getattr(r, 'original_router', None)\n"
    "        if sub is not None:\n"
    "            ctx = getattr(r, 'include_context', None)\n"
    "            walk(getattr(sub, 'routes', []), getattr(ctx, 'prefix', '') or prefix)\n"
    "        elif hasattr(r, 'routes'):\n"
    "            walk(r.routes, prefix + (path or ''))\n"
    "walk(app.routes, '')\n"
    "out = sorted(out)\n"
    "print('ROUTES:' + json.dumps(out))\n"
)


# --------------------------------------------------------------------- routes
def dump_live_routes() -> list[tuple[str, str]]:
    """Import the app in the backend environment and return [(method, path)]."""
    for cmd, cwd in ((["uv", "run", "python", "-c", DUMP_CODE], BACKEND),
                     ([sys.executable, "-c", DUMP_CODE], BACKEND)):
        try:
            res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=180)
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue
        for line in res.stdout.splitlines():
            if line.startswith("ROUTES:"):
                return [(m.upper(), p) for m, p in json.loads(line[7:])]
    raise SystemExit("could not read the app's routes (is backend/ importable?)")


def load_routes(args) -> list[tuple[str, str]]:
    if args.routes:
        data = json.loads(Path(args.routes).read_text(encoding="utf-8"))
        return [(m.upper(), p) for m, p in data]
    return dump_live_routes()


# --------------------------------------------------------------------- mounts
def norm(path: str) -> str:
    """Normalise a route path: strip query/trailing slash, param names -> {}."""
    path = path.split("?")[0].split("#")[0].rstrip("/")
    segs = []
    for s in path.strip("/").split("/"):
        if not s:
            continue
        segs.append("{}" if s.startswith("{") and s.endswith("}") else s)
    return "/" + "/".join(segs)


def _module_file(module: str) -> Path:
    return BACKEND / (module.replace(".", "/") + ".py")


def _declared_prefix(module: str, module_var: str) -> str:
    """The APIRouter(prefix=...) the module declares on the variable included."""
    f = _module_file(module)
    if not f.exists():
        return ""
    text = f.read_text(encoding="utf-8", errors="replace")
    for name, args in PREFIX_RE.findall(text):
        if name != module_var:
            continue
        m = INCLUDE_PREFIX_RE.search(args)
        return m.group(1) if m else ""
    return ""


def _inner_includes(module: str) -> list[tuple[str, str]]:
    """(alias, include prefix) for includes made INSIDE a router module.

    A module may compose sub-routers (macros mounts `export-import` and
    `backup` under its own prefix), so the page that names the module describes
    paths relative to those inner mounts too. Without this the differ reports a
    correct row as unverified — the exact false alarm that makes a check get
    ignored.
    """
    f = _module_file(module)
    if not f.exists():
        return []
    text = f.read_text(encoding="utf-8", errors="replace")
    out = []
    for alias, include_prefix in INCLUDE_RE.findall(text):
        out.append((alias, include_prefix or ""))
    return out


def build_mounts(router_file: Path = ROUTER_FILE) -> dict[str, str]:
    """module -> effective prefix, for every router the aggregator includes."""
    text = router_file.read_text(encoding="utf-8")
    aliases = {}
    for mod, name, alias in IMPORT_RE.findall(text):
        aliases[alias or name] = (mod, name)
    mounts: dict[str, str] = {}
    for alias, include_prefix in INCLUDE_RE.findall(text):
        if alias not in aliases:
            continue
        mod, var = aliases[alias]
        prefix = "/api/v1" + (include_prefix or "") + _declared_prefix(mod, var)
        mounts[mod] = norm(prefix) if prefix != "/api/v1" else "/api/v1"
    # second pass: sub-routers included inside a mounted module
    for mod, eff in list(mounts.items()):
        if not _module_file(mod).exists():
            continue
        inner_aliases = {
            (alias or name): (m, name)
            for m, name, alias in IMPORT_RE.findall(
                _module_file(mod).read_text(encoding="utf-8", errors="replace")
            )
        }
        for alias, include_prefix in _inner_includes(mod):
            if alias not in inner_aliases:
                continue
            sub, sub_var = inner_aliases[alias]
            prefix = eff + include_prefix + _declared_prefix(sub, sub_var)
            mounts.setdefault(sub, norm(prefix) if prefix != "/api/v1" else "/api/v1")
    return mounts


def child_modules(mounts: dict[str, str]) -> dict[str, list[str]]:
    """module -> the sub-routers it includes (one level; page_mounts walks)."""
    children: dict[str, list[str]] = {}
    for mod in mounts:
        if not _module_file(mod).exists():
            continue
        inner_aliases = {
            (alias or name): (m, name)
            for m, name, alias in IMPORT_RE.findall(
                _module_file(mod).read_text(encoding="utf-8", errors="replace")
            )
        }
        for alias, _ in _inner_includes(mod):
            sub = inner_aliases.get(alias, (None, None))[0]
            if sub and sub in mounts:
                children.setdefault(mod, []).append(sub)
    return children


def page_mounts(path_value: str, mounts: dict[str, str],
                children: dict[str, list[str]] | None = None) -> list[str]:
    """Effective prefixes for the code a page's `path:` names.

    A page naming a module that COMPOSES sub-routers (macros includes
    `export-import` and `backup`) describes paths under those mounts too, so the
    descendants are included — one missed sub-mount is one false alarm.

    The AGGREGATOR (`app.api.v1.router`) is not an included router, so it has no
    mount of its own; a page naming it describes the whole `/api/v1` surface.
    """
    children = children or {}
    named: list[str] = []
    aggregates = False
    for target in [t.strip() for t in path_value.split("+")]:
        target = target.split(" (")[0].strip().rstrip("/")
        if not target:
            continue
        if target.endswith(".py"):
            mod = target.replace("backend/", "", 1)[:-3].replace("/", ".")
            if mod in mounts:
                named.append(mod)
            elif mod == "app.api.v1.router":
                aggregates = True
            continue
        prefix = target.replace("backend/", "", 1) + "/"
        named.extend(mod for mod in mounts if mod.replace(".", "/").startswith(prefix))
    # walk the composition tree
    seen: set[str] = set()
    queue = list(named)
    while queue:
        mod = queue.pop()
        if mod in seen:
            continue
        seen.add(mod)
        queue.extend(children.get(mod, []))
    found = {mounts[m] for m in seen if m in mounts}
    if aggregates:
        found.add("/api/v1")
    return sorted(found)


# --------------------------------------------------------------------- claims
def page_claims(text: str) -> list[tuple[str, str]]:
    """(method, path) rows from the endpoint tables and heading rows."""
    out = []
    for line in text.splitlines():
        hm = HEADING_RE.match(line)
        if hm:
            out.append((hm.group(1), hm.group(2).rstrip(",")))
            continue
        rm = ROW_RE.match(line)
        if not rm:
            continue
        m = PATH_CELL_RE.match(line)
        if not m:
            continue
        path = m.group(2).strip()
        if not path.startswith("/"):
            continue
        method = rm.group(1)
        out.append((method, path.split("?")[0].split(" ")[0].rstrip(",")))
    return out


def frontmatter_path(text: str) -> str:
    m = re.search(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return ""
    pm = re.search(r"^path:\s*(.+)$", m.group(1), re.MULTILINE)
    return pm.group(1).strip().strip("\"'") if pm else ""


def claim_candidates(claim: str, mounts: list[str]) -> set[str]:
    """Every live-path form a claim may be written as: absolute, /api/v1-relative, mount-relative."""
    n = norm(claim)
    candidates = {n}
    if not n.startswith("/api/v1"):
        candidates.add(norm("/api/v1" + n))
        candidates.update(norm(m + n) for m in mounts)
    return candidates


def classify(claim: str, method: str, mounts: list[str],
             live: dict[str, set[str]], suffixes: set[str]) -> str:
    n = norm(claim)
    candidates = claim_candidates(claim, mounts)
    if any(c in live.get(method, ()) for c in candidates):
        return "exact" if n in live.get(method, ()) else "via mount"
    if n in suffixes:
        return "suffix"
    return "FALSE"


def omitted(mounts: list[str], claimed: set[str], live: dict[str, set[str]]) -> list[str]:
    """Live routes under the page's mounts that the page does not list."""
    out = []
    for m in mounts:
        if m.rstrip("/") == "/api/v1":
            continue  # the whole API: a page cannot list it, so omission is noise
        prefix = m.rstrip("/")
        for method, paths in live.items():
            for p in paths:
                if p == prefix or p.startswith(prefix + "/"):
                    if norm(p) not in claimed:
                        out.append(f"{method} {p}")
    return sorted(set(out))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quiet", action="store_true", help="print failures only")
    ap.add_argument("--routes", help="a JSON dump of [(method, path)] instead of importing the app")
    args = ap.parse_args()

    routes = load_routes(args)
    live: dict[str, set[str]] = {}
    suffixes: set[str] = set()
    for method, path in routes:
        n = norm(path)
        live.setdefault(method, set()).add(n)
        segs = n.strip("/").split("/")
        for i in range(len(segs)):
            suffixes.add("/" + "/".join(segs[i:]))

    mounts = build_mounts()
    children = child_modules(mounts)
    pages = sorted(ATLAS_API.rglob("*.md"))
    counts = {"exact": 0, "via mount": 0, "suffix": 0, "FALSE": 0}
    false_rows: list[str] = []
    unverified: list[str] = []
    omissions: list[tuple[int, str]] = []
    page_unmounted = 0
    total = 0

    for page in pages:
        text = page.read_text(encoding="utf-8", errors="replace")
        claims = page_claims(text)
        if not claims:
            continue
        rel = page.relative_to(REPO_ROOT / "wiki").as_posix()
        pm = page_mounts(frontmatter_path(text), mounts, children)
        if not pm:
            page_unmounted += 1
        claimed = set()
        for method, claim in claims:
            total += 1
            kind = classify(claim, method, pm, live, suffixes)
            counts[kind] += 1
            claimed.update(claim_candidates(claim, pm))
            if kind == "FALSE":
                false_rows.append(f"  [{rel}] {method} {claim}")
            elif kind == "suffix":
                unverified.append(f"  [{rel}] {method} {claim}")
        if pm:
            missing = omitted(pm, claimed, live)
            if missing:
                omissions.append((len(missing), rel))

    print("API ATLAS CLAIMS")
    print("================")
    print(f"  Routes             {len(routes)} served · {len(mounts)} router includes mapped")
    print(f"  Claims             {total} rows over {sum(1 for p in pages if page_claims(p.read_text(encoding='utf-8', errors='replace')))} pages")
    print(f"  Exact              {counts['exact']}")
    print(f"  Via mount          {counts['via mount']}")
    print(f"  Suffix only        {counts['suffix']}  (mount unverified)")
    print(f"  False              {counts['FALSE']}")
    if page_unmounted:
        print(f"  Pages without a mount {page_unmounted} (path: names no included router)")
    if not args.quiet:
        if false_rows:
            print("\nFALSE — no live route serves these:")
            for row in false_rows:
                print(row)
        if unverified:
            print("\nSUFFIX ONLY — a live route ends with the claim, but no derived mount produces it:")
            for row in unverified[:20]:
                print(row)
            if len(unverified) > 20:
                print(f"  … {len(unverified) - 20} more")
        if omissions:
            print(f"\nPAGES THAT OMIT LIVE ENDPOINTS (report only) — "
                  f"{sum(n for n, _ in omissions)} route(s) over {len(omissions)} page(s):")
            for n, rel in sorted(omissions, reverse=True)[:15]:
                print(f"  {rel}: {n} route(s) under its mounts are not listed")
            if len(omissions) > 15:
                print(f"  … {len(omissions) - 15} more page(s)")
    verdict = "ALL PASS" if counts["FALSE"] == 0 else f"{counts['FALSE']} false claim(s)"
    print(f"\n  RESULT: {verdict}")
    return 0 if counts["FALSE"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
