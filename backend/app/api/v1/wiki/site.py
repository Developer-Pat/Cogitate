"""The markdown site reader — shared by the wiki API and the untracked web site API.

One reader, two roots: the tracked `wiki/` corpus (`/api/v1/wiki`) and the
untracked `web/` project design pages (`/api/v1/web`). The two must resolve a
page the same way, because the frontend renders both with one viewer
(`frontend/src/pages/WikiViewer.tsx`) — markdown, mermaid figures, wikilinks.

The lookup order is the wiki's own and is reproduced here unchanged:
`<path>.md`, `<path>/index.md`, `<path>/README.md`, the directory's
`type: *-index` page, a recursive stem match (wikilinks may omit the directory
prefix), then `<path>.html`. Paths are contained to the root: `..` is refused
and the resolved file must sit under the resolved root.
"""

from __future__ import annotations

import re
from pathlib import Path

from fastapi import HTTPException


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Extract YAML frontmatter and return (frontmatter_dict, body)."""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return {}, text

    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break

    if end_idx is None:
        return {}, text

    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1:])

    fm: dict = {}
    for line in fm_lines:
        if ":" in line:
            key, _, val = line.partition(":")
            fm[key.strip()] = val.strip().strip('"\'\"')

    return fm, body


def build_tree(root: Path, dir_path: Path | None = None, prefix: str = "") -> list[dict]:
    """Build a recursive tree of markdown/HTML files under `root`.

    Hidden entries and `_archive` are skipped (the archive is not navigation).
    Paths are relative to `root` and extension-less — the URL's own shape.
    """
    dir_path = dir_path or root
    entries = []
    try:
        for entry in sorted(dir_path.iterdir()):
            if entry.name.startswith(".") or entry.name == "_archive":
                continue
            if entry.is_dir():
                child_prefix = f"{prefix}/{entry.name}" if prefix else entry.name
                sub = build_tree(root, entry, child_prefix)
                entries.append({
                    "name": entry.name,
                    "path": child_prefix,
                    "type": "directory",
                    "children": sub,
                })
            elif entry.suffix in (".md", ".html"):
                name = entry.stem
                # Read title from frontmatter (md) or <title> tag (html)
                try:
                    text = entry.read_text(encoding="utf-8")
                    if entry.suffix == ".md":
                        fm, _ = parse_frontmatter(text)
                        title = fm.get("title", name)
                    else:
                        m = re.search(r"<title>(.+?)</title>", text, re.IGNORECASE)
                        title = m.group(1) if m else name
                except Exception:
                    title = name
                entries.append({
                    "name": title,
                    "path": str(entry.relative_to(root).with_suffix("")),
                    "type": "file",
                })
    except PermissionError:
        pass
    return entries


def validate_request_path(path: str) -> str:
    """Normalise a requested path and refuse traversal; returns the clean path."""
    clean_path = Path(path).as_posix()
    if ".." in clean_path or clean_path.startswith("/"):
        raise HTTPException(status_code=400, detail="Invalid path")
    return clean_path


def resolve_page_path(root: Path, clean_path: str, *, missing_label: str = "Page") -> Path:
    """Map an extension-less path to the file it names, or raise 404."""
    file_path = root / f"{clean_path}.md"
    if not file_path.exists():
        # Try as index within a directory
        file_path = root / clean_path / "index.md"
    if not file_path.exists():
        # README.md was the old dir-index convention (retained for links)
        file_path = root / clean_path / "README.md"
    if not file_path.exists():
        # Index files now carry descriptive names (e.g. "Pages Index.md",
        # "UI Atlas.md") — find the directory's index by frontmatter type.
        _dir = root / clean_path
        if _dir.is_dir():
            for _md in sorted(_dir.glob("*.md")):
                try:
                    _fm, _ = parse_frontmatter(_md.read_text(encoding="utf-8"))
                    if _fm.get("type", "").endswith("-index"):
                        file_path = _md
                        break
                except Exception:
                    continue
    if not file_path.exists():
        # Search recursively — wikilinks may omit the directory prefix
        for md_file in root.rglob(f"{clean_path}.md"):
            # Ensure we're matching the stem, not a partial match
            if md_file.stem == clean_path.split("/")[-1]:
                file_path = md_file
                break
    if not file_path.exists():
        # Try as .html file
        file_path = root / f"{clean_path}.html"
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"{missing_label} not found: {clean_path}")

    # Ensure we're still within the root
    try:
        file_path = file_path.resolve()
        file_path.relative_to(root.resolve())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid path")
    return file_path


def page_payload(root: Path, file_path: Path, clean_path: str) -> dict:
    """The page dict a router's response model is built from.

    `clean_path` is the requested path (what the URL named), not the resolved
    file's path — a directory index answers under the directory's own URL.
    """
    text = file_path.read_text(encoding="utf-8")
    fm, body = parse_frontmatter(text)
    title = fm.get("title", file_path.stem)

    # Build children list (files in same directory)
    children = []
    if file_path.parent != root:
        for sibling in sorted(file_path.parent.iterdir()):
            if sibling.suffix == ".md" and sibling.name != file_path.name:
                try:
                    stext = sibling.read_text(encoding="utf-8")
                    sfm, _ = parse_frontmatter(stext)
                    children.append({
                        "name": sfm.get("title", sibling.stem),
                        "path": str(sibling.relative_to(root).with_suffix("")),
                    })
                except Exception:
                    pass

    return {
        "path": clean_path,
        "title": title,
        "content": body,
        "frontmatter": fm,
        "children": children,
    }
