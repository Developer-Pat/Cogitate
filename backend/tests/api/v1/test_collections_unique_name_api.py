"""One collection name per user: the create and rename paths refuse a duplicate with 409.

Filed from the "Create new collection" form creating for real: the API made a second
collection with a name that already exists (`create_collection` had no check; every
index was non-unique) and the pickers listed two rows with the same label. The guard
lives in `CollectionService` (pre-check + IntegrityError backstop on the unique
`ix_collections_name_user` index); both routers map its error to 409 with a plain sentence.
"""

import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy import Index

from app.domain.collections.models import Collection

pytestmark = pytest.mark.anyio


def _name(prefix: str = "Kits") -> str:
    return f"{prefix} {uuid.uuid4().hex[:8]}"


async def _create(client: AsyncClient, name: str, entity_type: str = "tool") -> dict:
    response = await client.post(
        "/api/v1/collections", json={"name": name, "entity_type": entity_type}
    )
    assert response.status_code == 201, response.text
    return response.json()


async def test_create_refuses_a_duplicate_name_with_409_and_a_sentence(client: AsyncClient) -> None:
    name = _name()
    await _create(client, name)

    refused = await client.post("/api/v1/collections", json={"name": name, "entity_type": "tool"})

    assert refused.status_code == 409, refused.text
    assert refused.json()["detail"] == f'A collection named "{name}" already exists.'
    listed = (await client.get("/api/v1/collections", params={"all": True})).json()
    assert sum(1 for c in listed["collections"] if c["name"] == name) == 1


async def test_create_refuses_the_name_across_entity_types(client: AsyncClient) -> None:
    """Names are one namespace per user, not per entity type — the index is (user_key, name)."""
    name = _name()
    await _create(client, name, entity_type="tool")

    refused = await client.post("/api/v1/collections", json={"name": name, "entity_type": "agent"})

    assert refused.status_code == 409, refused.text


async def test_create_allows_the_same_name_for_another_user(client: AsyncClient) -> None:
    name = _name()
    await _create(client, name)

    other = await client.post(
        "/api/v1/collections",
        json={"name": name, "entity_type": "tool", "user_key": f"other-{uuid.uuid4().hex[:6]}"},
    )

    assert other.status_code == 201, other.text


async def test_rename_refuses_another_collections_name(client: AsyncClient) -> None:
    first = await _create(client, _name("Alpha"))
    second = await _create(client, _name("Beta"))

    refused = await client.put(
        f"/api/v1/collections/{second['id']}", json={"name": first["name"]}
    )

    assert refused.status_code == 409, refused.text
    assert refused.json()["detail"] == f'A collection named "{first["name"]}" already exists.'
    stored = (await client.get(f"/api/v1/collections/{second['id']}")).json()
    assert stored["name"] == second["name"], "a refused rename changed the stored name"

    # Renaming to its own name, or to a free one, still works.
    same = await client.put(f"/api/v1/collections/{second['id']}", json={"name": second["name"]})
    assert same.status_code == 200, same.text
    fresh = _name("Gamma")
    renamed = await client.put(f"/api/v1/collections/{second['id']}", json={"name": fresh})
    assert renamed.status_code == 200, renamed.text
    assert renamed.json()["name"] == fresh


async def test_teams_create_and_rename_refuse_duplicates(client: AsyncClient) -> None:
    name = _name("Crew")
    created = await client.post("/api/v1/teams", json={"name": name, "entity_type": "agent"})
    assert created.status_code == 201, created.text
    team_id = created.json()["id"]

    refused = await client.post("/api/v1/teams", json={"name": name, "entity_type": "agent"})
    assert refused.status_code == 409, refused.text
    assert refused.json()["detail"] == f'A collection named "{name}" already exists.'

    other = await client.post("/api/v1/teams", json={"name": _name("Crew"), "entity_type": "agent"})
    other_id = other.json()["id"]
    refused_rename = await client.put(f"/api/v1/teams/{other_id}", json={"name": name})
    assert refused_rename.status_code == 409, refused_rename.text
    assert (await client.get(f"/api/v1/teams/{other_id}")).json()["name"] != name
    assert team_id


def test_model_declares_the_name_index_unique() -> None:
    indexes = {ix.name: ix for ix in Collection.__table__.indexes}
    index = indexes["ix_collections_name_user"]
    assert isinstance(index, Index)
    assert index.unique is True
    assert [c.name for c in index.columns] == ["user_key", "name"]
