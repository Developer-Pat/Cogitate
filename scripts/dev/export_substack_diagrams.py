#!/usr/bin/env python3
"""Export a Substack article's mermaid figures to light-theme PNGs beside the article.

The article (``web/substack/articles/<slug>/index.md``) keeps the mermaid source as the single
source of truth — the web reader renders those blocks live, dark, following the app. Substack
takes images only (avif, gif, jpg, jpeg, png, webp — no SVG, no mermaid), and its pages are
white, so this script renders each fence to a **light-theme PNG** in the article's own
``assets/`` folder, numbered in reading order and named after the heading above the figure:

    python3 scripts/dev/export_substack_diagrams.py web/substack/articles/<slug>/
    → web/substack/articles/<slug>/assets/01-the-honesty-loop.png  (…)

    --out DIR      write somewhere else
    --width N      target physical width in pixels (default 1500; scale is clamped 1×–2×)
    --dark         keep the article's own dark palette instead of the light Substack theme
    --chrome PATH  the Chromium binary (PATH then the Playwright cache are searched)

WHY a browser: mermaid draws labels as HTML (foreignObject), which SVG→PNG converters drop.
This drives the same headless Chromium the screenshot script uses (CDP over websockets — no new
dependency; `capture_screenshots` supplies the launcher/connection helpers) and reads the
rendered SVG's own box to size the shot. A leading `%%{init: …}%%` directive in a fence is
stripped unless `--dark`, so the article can keep the app's dark theme for previewing.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture_screenshots import (  # noqa: E402
    Cdp,
    find_chrome,
    launch_chrome,
    page_target,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MERMAID_JS = PROJECT_ROOT / "frontend" / "node_modules" / "mermaid" / "dist" / "mermaid.min.js"

#: The light palette — Substack pages are white. Same accents as the app's diagrams.
LIGHT_VARIABLES = {
    "background": "#ffffff",
    "primaryColor": "#eef2ff",
    "primaryTextColor": "#1e1b4b",
    "primaryBorderColor": "#6366f1",
    "lineColor": "#475569",
    "textColor": "#1f2937",
    "mainBkg": "#eef2ff",
    "nodeBorder": "#6366f1",
    "clusterBkg": "#f8fafc",
    "clusterBorder": "#cbd5e1",
    "edgeLabelBackground": "#ffffff",
    "labelBackground": "#ffffff",
    "labelTextColor": "#1f2937",
    "noteBkgColor": "#fef3c7",
    "noteTextColor": "#78350f",
    "noteBorderColor": "#d97706",
    "actorBkg": "#eef2ff",
    "actorBorder": "#6366f1",
    "actorTextColor": "#1e1b4b",
    "signalColor": "#475569",
    "signalTextColor": "#1f2937",
    "activationBkgColor": "#e0e7ff",
    "activationBorderColor": "#6366f1",
}

_FENCE = re.compile(r"^```mermaid\n([\s\S]*?)^```", re.M)
_HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*$", re.M)
_INIT_LINE = re.compile(r"^\s*%%\{init:.*\}%%\s*$", re.M)


def find_article(target: Path) -> Path:
    """The article markdown: a .md path, or a folder with index.md."""
    if target.is_dir():
        candidate = target / "index.md"
        if not candidate.is_file():
            raise SystemExit(f"{target} has no index.md")
        return candidate
    if not target.is_file():
        raise SystemExit(f"not found: {target}")
    return target


def collect_figures(text: str) -> list[dict]:
    """Every mermaid fence with its reading-order index and the heading above it."""
    figures = []
    headings = [(m.start(), m.group(1)) for m in _HEADING.finditer(text)]
    for n, m in enumerate(_FENCE.finditer(text), start=1):
        code = m.group(1).rstrip("\n")
        title = ""
        for pos, raw in headings:
            if pos < m.start():
                title = raw
            else:
                break
        figures.append({"index": n, "title": title, "code": code})
    return figures


def slugify(title: str, fallback: str) -> str:
    text = re.sub(r"[`*_\[\]()#]", "", title).strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text[:48].rstrip("-") or fallback


def build_html(code: str, dark: bool, mermaid_js: str) -> str:
    """A white page with one mermaid fence; sets document.title='ready' once drawn."""
    if not dark:
        code = _INIT_LINE.sub("", code).strip()
    init = (
        "{ theme: 'default' }"
        if dark
        else "{ theme: 'base', themeVariables: " + json.dumps(LIGHT_VARIABLES) + " }"
    )
    return f"""<!doctype html>
<html><head><meta charset="utf-8">
<style>
  html, body {{ margin: 0; padding: 0; background: #ffffff; }}
  #wrap {{ display: inline-block; padding: 24px; background: #ffffff; }}
</style>
</head><body>
<div id="wrap"><pre class="mermaid" id="diagram"></pre></div>
<script>{mermaid_js}</script>
<script>
  mermaid.initialize(Object.assign({{ startOnLoad: false, securityLevel: 'loose',
    flowchart: {{ useMaxWidth: false, htmlLabels: true }},
    sequence: {{ useMaxWidth: false }},
    state: {{ useMaxWidth: false }} }}, {init}));
  document.getElementById('diagram').textContent = {json.dumps(code)};
  mermaid.run({{ nodes: [document.getElementById('diagram')] }}).then(() => {{
    document.title = 'ready';
  }}).catch((err) => {{ document.title = 'error: ' + (err && err.message || err); }});
</script>
</body></html>
"""


def wait_ready(cdp: Cdp, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        title = cdp.evaluate("document.title") or ""
        if title == "ready":
            return
        if title.startswith("error"):
            raise SystemExit(f"mermaid failed: {title}")
        time.sleep(0.1)
    raise SystemExit("mermaid never finished rendering")


def navigate(cdp: Cdp, url: str) -> None:
    cdp.call("Page.enable")
    cdp.call("Runtime.enable")
    cdp.call("Page.navigate", url=url)
    deadline = time.time() + 15.0
    while time.time() < deadline:
        state = cdp.evaluate("document.readyState")
        if state == "complete":
            return
        time.sleep(0.05)


def render_one(cdp: Cdp, html_path: Path, out_path: Path, width: int, dark: bool) -> tuple[int, int]:
    navigate(cdp, html_path.resolve().as_uri())
    wait_ready(cdp)
    # The page's own viewport stays large (2400×2400) — resizing it to the figure's box would
    # re-lay-out the page and clip the diagram. Instead clip the capture to the figure's wrapper.
    box = cdp.evaluate(
        "(() => { const w = document.getElementById('wrap');"
        " const r = w.getBoundingClientRect();"
        " return { w: Math.ceil(r.width), h: Math.ceil(r.height) }; })()"
    )
    w, h = int(box["w"]), int(box["h"])
    scale = max(1.0, min(2.0, round(width / max(w, 1), 2)))
    shot = cdp.call(
        "Page.captureScreenshot",
        format="png",
        captureBeyondViewport=True,
        clip={"x": 0, "y": 0, "width": w, "height": h, "scale": scale},
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(base64.b64decode(shot["data"]))
    return round(w * scale), round(h * scale)


def main() -> int:
    parser = argparse.ArgumentParser(description="Export a Substack article's mermaid figures to PNGs")
    parser.add_argument("article", help="the article file, or its folder (index.md)")
    parser.add_argument("--out", help="output folder (default: <article folder>/assets)")
    parser.add_argument("--width", type=int, default=1500, help="target physical width (px)")
    parser.add_argument("--dark", action="store_true", help="keep the article's own dark theme")
    parser.add_argument("--chrome", help="the Chromium binary")
    args = parser.parse_args()

    article = find_article(Path(args.article))
    text = article.read_text(encoding="utf-8")
    figures = collect_figures(text)
    if not figures:
        print(f"{article}: no mermaid fences")
        return 0
    if not MERMAID_JS.is_file():
        raise SystemExit(f"mermaid bundle not found: {MERMAID_JS} (run `npm install` in frontend/)")
    mermaid_js = MERMAID_JS.read_text(encoding="utf-8")

    out_dir = Path(args.out) if args.out else article.parent / "assets"
    binary = find_chrome(args.chrome)

    with tempfile.TemporaryDirectory(prefix="substack-figures-") as tmp:
        tmpdir = Path(tmp)
        html_path = tmpdir / "figure.html"
        proc, port = launch_chrome(binary, 2400, 2400, 1)
        try:
            cdp = Cdp(page_target(port))
            cdp.call("Page.enable")
            cdp.call("Runtime.enable")
            cdp.call(
                "Emulation.setDeviceMetricsOverride",
                width=2400,
                height=2400,
                deviceScaleFactor=1,
                mobile=False,
            )
            for fig in figures:
                html_path.write_text(
                    build_html(fig["code"], args.dark, mermaid_js), encoding="utf-8"
                )
                name = f"{fig['index']:02d}-{slugify(fig['title'], 'diagram')}.png"
                out_path = out_dir / name
                pw, ph = render_one(cdp, html_path, out_path, args.width, args.dark)
                print(f"{out_path}  ({pw}×{ph})")
        finally:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except Exception:  # noqa: BLE001
                proc.kill()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
