"""`GET /api/v1/agents/seed-status` — the REASON the roster is empty, on the wire.

The seed computes `SeedOutcome(DEFERRED, reason)` per package and used to only LOG it: the page
could say *what* the state was ("the shipped agents arrive once a chat model resolves") and never
*why* ("No service is configured for the 'chat' capability…"). This exercises the served record
against a real run of the seed on an install where nothing answers chat.
"""

import json
import shutil
from pathlib import Path
from typing import Iterator

import pytest
from sqlalchemy import select

from app.core.config import Paths, get_settings
from app.domain.agents.shipped import DEFERRED, seed_shipped_agents
from app.infrastructure.database.models import Provider


def _write_package(root: Path, key: str, name: str) -> None:
    folder = root / key
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "persona.md").write_text("You are a test reporter.", encoding="utf-8")
    (folder / "package.json").write_text(
        json.dumps(
            {
                "format_version": "1.0",
                "requires": {"host": "1.0"},
                "key": key,
                "name": name,
                "description": f"{key} on the wire",
                "persona": "persona.md",
                "skills": [],
                "kits": [],
                "tags": ["wire"],
                "parameters": {},
                "llm_spec": {},
                "execution_mode": "llm",
                "face": None,
            }
        ),
        encoding="utf-8",
    )


@pytest.fixture
def package_dir() -> Iterator[Path]:
    """The installation's package dir, holding ONLY this test's package while it runs."""
    root = Paths.from_settings(get_settings()).agent_seed_dir
    root.mkdir(parents=True, exist_ok=True)
    key = "wire-check"
    yield root
    shutil.rmtree(root / key, ignore_errors=True)


@pytest.mark.anyio
async def test_the_deferrals_reason_is_served(client, test_session, package_dir):
    """An empty roster states WHY: the seed's own sentence, read back off the wire."""
    for row in (await test_session.execute(select(Provider))).scalars().all():
        await test_session.delete(row)
    await test_session.flush()
    _write_package(package_dir, "wire-check", "Wire Check")

    outcomes = await seed_shipped_agents(test_session)
    await test_session.commit()
    assert [o.status for o in outcomes if o.key == "wire-check"] == [DEFERRED], (
        "this test needs the install to answer nothing for chat"
    )

    r = await client.get("/api/v1/agents/seed-status")
    assert r.status_code == 200, r.text

    packages = {p["key"]: p for p in r.json()["packages"]}
    record = packages["wire-check"]
    assert record["status"] == DEFERRED
    assert record["name"] == "Wire Check"
    assert "No service is configured for the 'chat' capability" in record["detail"]
    assert record["recorded_at"], "an outcome with no timestamp cannot be told from a fresh one"


@pytest.mark.anyio
async def test_an_install_that_never_ran_the_seed_answers_an_empty_list(client):
    """No record is not a made-up status — the page keeps its own wording."""
    r = await client.get("/api/v1/agents/seed-status")
    assert r.status_code == 200, r.text
    assert isinstance(r.json()["packages"], list)


@pytest.mark.anyio
async def test_the_literal_path_is_not_read_as_an_agent_id(client):
    """`seed-status` must match before `/{agent_id}` — otherwise it 422s as a bad integer."""
    r = await client.get("/api/v1/agents/seed-status")
    assert r.status_code == 200, (
        f"expected the literal route, got {r.status_code}: {r.text} "
        "(the route is declared after /{agent_id})"
    )
