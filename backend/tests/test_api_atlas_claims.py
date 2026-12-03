"""The API-atlas claim differ — claims checked against the routes the app mounts.

`scripts/core/check_api_atlas.py` closes the gap the atlas validator leaves: it
validates a page's `path:` FILE, never an endpoint claim, so four rows naming a
router that never existed (`/api/v1/messages`) passed every gate. The differ
reads `app.routes` out of the app itself and classifies each `| method | path |`
row: exact, via the router's mount, suffix-only (mount unverified), or FALSE.

These tests cover the pure parts (normalisation, row extraction, mount
derivation, classification) plus one end-to-end run, so a green here means the
live atlas has zero false claims.
"""
import importlib.util
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]  # path-ok: locates the SOURCE tree to read source files; only DATA follows the installation root
SCRIPT = REPO_ROOT / "scripts" / "core" / "check_api_atlas.py"


def _load():
    spec = importlib.util.spec_from_file_location("cogitate_api_atlas_diff_under_test", SCRIPT)
    assert spec and spec.loader, f"cannot load {SCRIPT}"
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_norm_collapses_params_and_strips_query():
    m = _load()
    assert m.norm("/api/v1/agents/{agent_id}/card") == "/api/v1/agents/{}/card"
    assert m.norm("/api/v1/agents/{agent_id}?hard=true") == "/api/v1/agents/{}"
    assert m.norm("/api/v1/agents/") == "/api/v1/agents"


def test_claims_come_from_the_table_only():
    m = _load()
    text = """
| Method | Path | Purpose |
|---|---|---|
| `GET` | `/agents` | List |
| `DELETE` | `/agents/{agent_id}?hard=true` | Scrub |

Prose mentioning `/api/v1/agents` is not a claim.
"""
    rows = m.page_claims(text)
    assert ("GET", "/agents") in rows
    assert ("DELETE", "/agents/{agent_id}") in rows
    assert len(rows) == 2


def test_heading_rows_are_claims_too():
    """A page that states endpoints as `### GET /path` headings used to yield
    zero claims — and a claim-less page was skipped by the omission pass."""
    m = _load()
    text = """## Endpoints

### GET /agents

### POST /agents/{agent_id}/card
"""
    assert m.page_claims(text) == [
        ("GET", "/agents"),
        ("POST", "/agents/{agent_id}/card"),
    ]


def test_websocket_rows_are_claims():
    m = _load()
    text = """
| Method | Path | Purpose |
|---|---|---|
| `WS` | `/agent-chat/ws` | Chat stream |
| `WEBSOCKET` | `/agent-chat/ws/ui` | UI bridge |
"""
    rows = m.page_claims(text)
    assert ("WS", "/agent-chat/ws") in rows
    assert ("WEBSOCKET", "/agent-chat/ws/ui") in rows


def test_mounts_resolve_router_includes_and_their_sub_routers():
    m = _load()
    mounts = m.build_mounts()
    assert "/api/v1/agents" in mounts.values()
    # macros composes two sub-routers, each with its own prefix
    assert "/api/v1/macros" in mounts.values()
    assert "/api/v1/macros/export-import" in mounts.values()
    assert "/api/v1/macros/backup" in mounts.values()


def test_the_aggregator_page_is_mounted_at_the_api_root():
    """`root.md` names the aggregator, which is not an included router; it used
    to have no mount at all, so its claims were classified but never omission-
    checked."""
    m = _load()
    assert m.page_mounts("backend/app/api/v1/router.py", m.build_mounts(), {}) == [
        "/api/v1"
    ]


def test_a_page_naming_a_composing_router_gets_its_sub_routers_mounts():
    m = _load()
    mounts = m.build_mounts()
    children = m.child_modules(mounts)
    found = m.page_mounts("backend/app/api/v1/macros/router.py", mounts, children)
    assert "/api/v1/macros" in found
    assert "/api/v1/macros/export-import" in found


def test_classification_of_the_four_classes():
    m = _load()
    live = {
        "GET": {"/api/v1/agents", "/api/v1/macros/export-import/all"},
        "POST": {"/api/v1/agents"},
    }
    suffixes = {"/agents", "/agents/{}", "/all", "/export-import/all", "/messages"}
    assert m.classify("/api/v1/agents", "GET", ["/api/v1/agents"], live, suffixes) == "exact"
    # the same row written router-relative resolves through the page's mount
    assert m.classify("/agents", "GET", ["/api/v1/agents"], live, suffixes) == "via mount"
    assert m.classify("/all", "GET", ["/api/v1/macros/export-import"], live, suffixes) == "via mount"
    # nothing under the derived mount produces it — a live route merely ends with it
    assert m.classify("/all", "GET", ["/api/v1/macros"], live, suffixes) == "suffix"
    assert m.classify("/api/v1/messages/read", "POST", [], live, suffixes) == "FALSE"


def test_omissions_do_not_count_rows_written_through_the_mount():
    """A row written router-relative LISTS the route; omission must read it that way.

    The reported count is B4's worklist, so a comparison that only accepted the
    claim's literal norm would re-report every mount-relative row as missing
    (measured: 54 of 54 `providers` routes "omitted" while the page listed 49).
    """
    m = _load()
    mounts = ["/api/v1/providers"]
    live = {"GET": {"/api/v1/providers/config", "/api/v1/providers/config/{}"}}
    claimed = set()
    for claim in ("/config", "/config/{provider_id}"):
        claimed.update(m.claim_candidates(claim, mounts))
    assert m.omitted(mounts, claimed, live) == []
    live["GET"].add("/api/v1/providers/quota")
    assert m.omitted(mounts, claimed, live) == ["GET /api/v1/providers/quota"]


def test_the_live_atlas_has_no_false_claims():
    """End-to-end: the differ runs green on the shipped atlas."""
    result = subprocess.run(
        ["python3", str(SCRIPT), "--quiet"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == 0, (
        f"API atlas claims failed (rc={result.returncode})\n"
        f"{result.stdout[-2000:]}\n{result.stderr[-1000:]}"
    )
    assert "RESULT: ALL PASS" in result.stdout
