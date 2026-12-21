"""The web site API router — the untracked project design pages.

Serves markdown files from the project's `web/` directory at `/api/v1/web/*`.
That directory is GITIGNORED (`.gitignore`: `/web/`): the pages are working
design documents, never committed, and no wiki gate scans them. The tracked
`wiki/` corpus stays the published record.

The reader is the wiki's own (`app.api.v1.wiki.site`), so a project page renders
in the same viewer as a wiki page — markdown, mermaid figures, wikilinks — at
`/web/<path>`.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Response
from pydantic import BaseModel

from app.api.v1.wiki.site import (
    build_tree,
    page_payload,
    resolve_page_path,
    validate_request_path,
)
from app.core.config import Paths, get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/web", tags=["web"])

WEB_ROOT = Paths.from_settings(get_settings()).web_dir


class WebPageResponse(BaseModel):
    path: str
    title: str
    content: str
    frontmatter: dict
    children: list[dict]


class WebIndexResponse(BaseModel):
    tree: list[dict]


@router.get("", response_model=WebIndexResponse)
@router.get("/", response_model=WebIndexResponse)
async def get_web_index(response: Response):
    """Return the web site's tree; an absent `web/` directory is an empty site, not 404."""
    response.headers["Cache-Control"] = "no-cache"
    if not WEB_ROOT.exists():
        return WebIndexResponse(tree=[])
    return WebIndexResponse(tree=build_tree(WEB_ROOT))


@router.get("/{path:path}", response_model=WebPageResponse)
async def get_web_page(path: str, response: Response):
    """Return a web page by its file path (without .md)."""
    response.headers["Cache-Control"] = "no-cache"
    if not path:
        path = "index"

    clean_path = validate_request_path(path)
    file_path = resolve_page_path(WEB_ROOT, clean_path, missing_label="Web page")
    text = file_path.read_text(encoding="utf-8")
    if file_path.suffix == ".html":
        # Serve HTML files directly as raw content (same as the wiki reader)
        from fastapi.responses import HTMLResponse
        return HTMLResponse(content=text)
    return WebPageResponse(**page_payload(WEB_ROOT, file_path, clean_path))
