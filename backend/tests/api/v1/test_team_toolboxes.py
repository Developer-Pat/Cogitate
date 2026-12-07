"""The team toolbox routes — a toolkit expands into per-tool rows carrying its id (comp 133).

The Collectives page's "Add toolboxes" control used to post a toolkit id to the tool route, where the
schema refused `source_type: 'toolbox'` (422) and the service found no `Tool` row (400). The ruling was
B: a real backend seam that expands `collection_items` into one row per tool, `source_type='toolbox'`
and `source_id` = the toolkit, removable as one act.
"""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.collections.models import Collection, CollectionItem
from app.domain.tools.models import Tool

GHOST_TOOL_ID = "00000000-0000-0000-0000-000000000000"


async def _seed(session: AsyncSession) -> tuple[str, str, list[str]]:
    """A collective, a toolkit holding two real tools and one ghost, committed for the client's session."""
    team_id, kit_id = str(uuid.uuid4()), str(uuid.uuid4())
    session.add(Collection(id=team_id, user_key="default", name="Toolbox Test Crew", entity_type="agent"))
    session.add(Collection(id=kit_id, user_key="default", name="Toolbox Test Kit", entity_type="tool"))
    # Explicit ids, added one at a time: a multi-row insert over the UUID-typed id column trips
    # SQLAlchemy's insertmanyvalues sentinel bug on SQLite.
    tools = [
        Tool(id=str(uuid.uuid4()), name=f"Toolbox Probe {n}", slug=f"toolbox-probe-{n}", description="probe tool")
        for n in (1, 2)
    ]
    for tool in tools:
        session.add(tool)
    await session.flush()

    for tool in tools:
        session.add(
            CollectionItem(
                id=str(uuid.uuid4()),
                collection_id=kit_id,
                entity_id=tool.id,
                entity_type="tool",
                entity_name=tool.name,
            )
        )
    # A kit item naming a tool that does not exist is skipped, not fatal.
    session.add(
        CollectionItem(
            id=str(uuid.uuid4()),
            collection_id=kit_id,
            entity_id=GHOST_TOOL_ID,
            entity_type="tool",
            entity_name="ghost",
        )
    )
    await session.commit()
    return team_id, kit_id, [tool.id for tool in tools]


@pytest.mark.anyio
async def test_assign_expands_the_toolkit_with_provenance(
    client: AsyncClient, test_session: AsyncSession
) -> None:
    team_id, kit_id, tool_ids = await _seed(test_session)

    response = await client.post(f"/api/v1/teams/{team_id}/toolboxes", json={"collection_id": kit_id})

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["created"] == 2
    assert set(body["tool_ids"]) == set(tool_ids)

    listed = (await client.get(f"/api/v1/teams/{team_id}/tools")).json()
    assert listed["total"] == 2
    for row in listed["tools"]:
        assert row["source_type"] == "toolbox"
        assert row["source_id"] == kit_id
        assert row["tool_id"] in tool_ids


@pytest.mark.anyio
async def test_repeat_assign_refuses_and_the_whole_set_is_removable(
    client: AsyncClient, test_session: AsyncSession
) -> None:
    team_id, kit_id, _ = await _seed(test_session)
    assert (await client.post(f"/api/v1/teams/{team_id}/toolboxes", json={"collection_id": kit_id})).status_code == 201

    # A repeat assign creates nothing — a 400, not a silent no-op.
    repeat = await client.post(f"/api/v1/teams/{team_id}/toolboxes", json={"collection_id": kit_id})
    assert repeat.status_code == 400, repeat.text

    removed = await client.delete(f"/api/v1/teams/{team_id}/toolboxes/{kit_id}")
    assert removed.status_code == 204, removed.text
    listed = (await client.get(f"/api/v1/teams/{team_id}/tools")).json()
    assert listed["total"] == 0

    # Naming a toolkit that is not assigned is a 404, not a silent success.
    again = await client.delete(f"/api/v1/teams/{team_id}/toolboxes/{kit_id}")
    assert again.status_code == 404, again.text


@pytest.mark.anyio
async def test_assign_refuses_an_unknown_collective_or_a_non_toolkit(
    client: AsyncClient, test_session: AsyncSession
) -> None:
    team_id, kit_id, _ = await _seed(test_session)

    missing_team = await client.post(
        f"/api/v1/teams/{uuid.uuid4()}/toolboxes", json={"collection_id": kit_id}
    )
    assert missing_team.status_code == 400, missing_team.text

    # The collective itself is not a toolkit (entity_type 'agent').
    wrong_kind = await client.post(
        f"/api/v1/teams/{team_id}/toolboxes", json={"collection_id": team_id}
    )
    assert wrong_kind.status_code == 400, wrong_kind.text
