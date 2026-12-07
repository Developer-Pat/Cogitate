"""A malformed cron is refused at the trigger WRITE path (comp 107).

`ScheduleConfig`'s five-part rule had no production importer: `POST /triggers` validated through the
router's own schema (which checks only that `cron` is a string), the update path validated nothing, and
`ExaSchedulePanel` printed a ✔ VERIFIED read-back over the stored row. Both writes now run the rule.
"""

import uuid

import pytest
from httpx import AsyncClient


def _create_body(trigger_id: str, cron: str) -> dict:
    return {
        "id": trigger_id,
        "workflow_id": "agent-hello",
        "trigger_type": "schedule",
        # disabled: nothing gets armed on the test box
        "config": {"cron": cron, "timezone": "UTC", "enabled": False},
        "name": "Cron validation probe",
    }


@pytest.mark.anyio
async def test_create_refuses_a_malformed_cron(client: AsyncClient) -> None:
    trigger_id = f"cron-probe-{uuid.uuid4().hex[:8]}"

    response = await client.post("/api/v1/triggers", json=_create_body(trigger_id, "every morning"))

    assert response.status_code == 422, response.text
    listed = (await client.get("/api/v1/triggers")).json()
    assert all(t["id"] != trigger_id for t in listed), "a refused trigger was stored anyway"


@pytest.mark.anyio
async def test_update_refuses_a_malformed_cron_and_keeps_the_stored_one(client: AsyncClient) -> None:
    trigger_id = f"cron-probe-{uuid.uuid4().hex[:8]}"
    created = await client.post("/api/v1/triggers", json=_create_body(trigger_id, "0 4 1 1 *"))
    assert created.status_code == 200, created.text

    try:
        refused = await client.put(
            f"/api/v1/triggers/{trigger_id}",
            json={"config": {"cron": "0 4 1 1", "timezone": "UTC", "enabled": False}},
        )
        assert refused.status_code == 422, refused.text

        stored = await client.get(f"/api/v1/triggers/{trigger_id}")
        assert stored.status_code == 200, stored.text
        assert stored.json()["config"]["cron"] == "0 4 1 1 *", "the refused cron was stored anyway"

        accepted = await client.put(
            f"/api/v1/triggers/{trigger_id}",
            json={"config": {"cron": "30 4 1 1 *", "timezone": "UTC", "enabled": False}},
        )
        assert accepted.status_code == 200, accepted.text
        assert accepted.json()["config"]["cron"] == "30 4 1 1 *"
    finally:
        await client.delete(f"/api/v1/triggers/{trigger_id}")
