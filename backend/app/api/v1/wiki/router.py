"""Wiki Viewer API Router.

Serves markdown files from the project's wiki/ directory.
Mounts at /api/v1/wiki/* via api/v1/router.py.
"""

from __future__ import annotations

import logging
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

from app.api.v1.wiki.site import (
    build_tree,
    page_payload,
    parse_frontmatter,
    resolve_page_path,
    validate_request_path,
)
from app.core.config import Paths, get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/wiki", tags=["wiki"])

WIKI_ROOT = Paths.from_settings(get_settings()).wiki_dir


class WikiPageResponse(BaseModel):
    path: str
    title: str
    content: str
    frontmatter: dict
    children: list[dict]


class WikiIndexResponse(BaseModel):
    tree: list[dict]


class WikiHelpListResponse(BaseModel):
    context: str
    pages: list[dict]


@router.get("", response_model=WikiIndexResponse)
@router.get("/", response_model=WikiIndexResponse)
async def get_wiki_index(response: Response):
    """Return the full wiki tree structure."""
    # THE NO-CACHE (2026-08-30, the user's 'got nothing'): the wiki's
    # mutable — a browser's heuristic cache (from before a help page
    # landed) made the Help modal miss new pages.
    response.headers["Cache-Control"] = "no-cache"
    if not WIKI_ROOT.exists():
        raise HTTPException(status_code=404, detail="Wiki directory not found")
    tree = build_tree(WIKI_ROOT)
    return WikiIndexResponse(tree=tree)


@router.get("/help", response_model=WikiHelpListResponse)
async def get_wiki_help_context(context: str, response: Response):
    """
    Return help pages for a given context (category), sorted by frontmatter 'order'.
    Used by HelpModal to load context-sensitive help content.
    """
    response.headers["Cache-Control"] = "no-cache"
    help_dir = WIKI_ROOT / "help"
    if not help_dir.exists():
        raise HTTPException(status_code=404, detail="Help directory not found")

    pages = []
    for md_file in sorted(help_dir.glob("*.md")):
        try:
            text = md_file.read_text(encoding="utf-8")
            fm, body = parse_frontmatter(text)
            category = fm.get("category", "")
            if category == context:
                order_str = fm.get("order", "99")
                try:
                    order = int(order_str)
                except ValueError:
                    order = 99
                pages.append({
                    "slug": md_file.stem,
                    "title": fm.get("title", md_file.stem),
                    "category": category,
                    "subtopic": fm.get("subtopic", "General"),
                    "order": order,
                    "content": body,
                    "summary": fm.get("summary", ""),
                    "frontmatter": fm,
                })
        except Exception as e:
            logger.warning(f"Failed to parse help page {md_file.name}: {e}")

    # Sort by order, then by title
    pages.sort(key=lambda p: (p["order"], p["title"]))

    return WikiHelpListResponse(context=context, pages=pages)


class WikiSearchResponse(BaseModel):
    query: str
    results: list[dict]
    count: int


@router.get("/search", response_model=WikiSearchResponse)
async def search_wiki(q: str = "", prefix: str = ""):
    """Search the wiki by title + content keywords.

    THE EXPERTISE WIRING (2026-08-22): Exa hit /wiki/index -> 404 and
    gave up — there was no search. This scans the wiki's markdown files
    (title + body, frontmatter-aware) and returns ranked matches, so an
    agent can FIND pages, not just fetch known paths.

    THE NAMESPACE FILTER (2026-09-15, the ask-Exa command verbs): the
    `dev` and `atlas` verbs are namespace-scoped — "dev architecture"
    means a note under dev-notes/ — and the GLOBAL top-10 can crowd a
    namespace out entirely, so the verb would find nothing while ten
    unrelated pages scored higher. Filtering here (before scoring) keeps
    the verb honest.
    """
    q = q.strip()
    if not q or not WIKI_ROOT.exists():
        return WikiSearchResponse(query=q, results=[], count=0)

    # tokenize the query (lowercase, split on non-alphanumerics)
    import re as _re
    terms = [t for t in _re.split(r"[^a-zA-Z0-9]+", q.lower()) if t]

    # a namespace scope, normalised ("dev-notes/", "/dev-notes" -> "dev-notes")
    scope = prefix.strip().strip("/")

    results = []
    for md_file in WIKI_ROOT.rglob("*.md"):
        if "_archive" in md_file.parts or md_file.name.startswith("."):
            continue
        if scope and not str(md_file.relative_to(WIKI_ROOT)).startswith(scope + "/"):
            continue
        try:
            text = md_file.read_text(encoding="utf-8")
        except Exception:
            continue
        fm, body = parse_frontmatter(text)
        title = fm.get("title", md_file.stem)
        haystack = f"{title} {body}".lower()

        # score: title hits weigh 3x, body hits 1x; require >=1 term
        score = 0
        for t in terms:
            if t in title.lower():
                score += 3
            elif t in haystack:
                score += 1
        if score == 0:
            continue

        # snippet around the first term hit
        snippet = ""
        for t in terms:
            idx = haystack.find(t)
            if idx >= 0:
                start = max(0, idx - 60)
                snippet = body[start:idx + 120].strip()
                break
        rel = str(md_file.relative_to(WIKI_ROOT).with_suffix(""))
        results.append({
            "path": rel,
            "title": title,
            "score": score,
            "snippet": (snippet or body[:240]).replace("\n", " ")[:300],
        })

    results.sort(key=lambda r: r["score"], reverse=True)
    return WikiSearchResponse(query=q, results=results[:10], count=len(results))


@router.get("/{path:path}", response_model=WikiPageResponse)
async def get_wiki_page(path: str, response: Response):
    """Return a wiki page by its file path (without .md)."""
    response.headers["Cache-Control"] = "no-cache"
    if not path:
        path = "index"

    clean_path = validate_request_path(path)
    file_path = resolve_page_path(WIKI_ROOT, clean_path, missing_label="Wiki page")
    text = file_path.read_text(encoding="utf-8")
    if file_path.suffix == ".html":
        # Serve HTML files directly as raw content
        from fastapi.responses import HTMLResponse
        return HTMLResponse(content=text)
    return WikiPageResponse(**page_payload(WIKI_ROOT, file_path, clean_path))
