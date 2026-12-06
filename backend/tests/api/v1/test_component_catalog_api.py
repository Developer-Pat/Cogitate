"""The component catalog endpoint — what a client is handed.

The unit tests pin the catalog against the registries; this pins the WIRE: the route
answers 200 with every slot, and the field names are the ones the clients read.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.anyio
async def test_catalog_lists_every_slot(client: AsyncClient) -> None:
    response = await client.get("/api/v1/cognitive-pipeline/components")

    assert response.status_code == 200
    payload = response.json()
    keys = [slot["key"] for slot in payload["components"]]
    assert keys == [
        "context_builder",
        "executor",
        "memory_manager",
        "response_formatter",
    ]
    for slot in payload["components"]:
        assert slot["label"], f"{slot['key']} arrived without a label"
        assert slot["strategies"], f"{slot['key']} arrived with no strategies"


@pytest.mark.anyio
async def test_catalog_carries_the_skill_aware_builder(client: AsyncClient) -> None:
    """The regression that started this: the fourth context builder must be on the wire."""
    response = await client.get("/api/v1/cognitive-pipeline/components")

    context = next(s for s in response.json()["components"] if s["key"] == "context_builder")
    names = [option["name"] for option in context["strategies"]]
    assert names == ["default", "augmented", "minimal", "skill_aware"]
    skill_aware = next(o for o in context["strategies"] if o["name"] == "skill_aware")
    assert skill_aware["description"] == "Injects skills from global and per-agent skill files"
