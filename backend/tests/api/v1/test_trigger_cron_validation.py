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


@pytest.mark.anyio
async def test_create_refuses_a_schedule_the_scheduler_cannot_arm(client: AsyncClient) -> None:
    """Five fields is not enough: an out-of-range field or an unknown timezone would pass
    ScheduleConfig's five-part check, then fail at arm time (`add_job` logs and returns False) —
    the row stored and confirmed for a schedule that never fires."""
    trigger_id = f"cron-probe-{uuid.uuid4().hex[:8]}"

    out_of_range = _create_body(trigger_id, "99 99 31 13 9")
    refused = await client.post("/api/v1/triggers", json=out_of_range)
    assert refused.status_code == 422, refused.text

    bad_tz = _create_body(trigger_id, "0 9 * * *")
    bad_tz["config"]["timezone"] = "Mars/Olympus"
    refused_tz = await client.post("/api/v1/triggers", json=bad_tz)
    assert refused_tz.status_code == 422, refused_tz.text

    listed = (await client.get("/api/v1/triggers")).json()
    assert all(t["id"] != trigger_id for t in listed), "a refused trigger was stored anyway"


@pytest.mark.anyio
async def test_a_partial_update_is_validated_as_the_merged_config(client: AsyncClient) -> None:
    """`PUT` merges `config` onto the stored one, so a single-key write is legal — the rule must
    run on the MERGED dict (a partial with no cron is not an invalid schedule), and still refuse
    an unarmable merged result."""
    trigger_id = f"cron-probe-{uuid.uuid4().hex[:8]}"
    created = await client.post("/api/v1/triggers", json=_create_body(trigger_id, "0 4 1 1 *"))
    assert created.status_code == 200, created.text

    try:
        disabled = await client.put(
            f"/api/v1/triggers/{trigger_id}", json={"config": {"enabled": False}}
        )
        assert disabled.status_code == 200, disabled.text
        assert disabled.json()["config"]["cron"] == "0 4 1 1 *"
        assert disabled.json()["config"]["timezone"] == "UTC"
        assert disabled.json()["config"]["enabled"] is False

        moved = await client.put(
            f"/api/v1/triggers/{trigger_id}", json={"config": {"timezone": "America/Chicago"}}
        )
        assert moved.status_code == 200, moved.text
        assert moved.json()["config"]["timezone"] == "America/Chicago"
        assert moved.json()["config"]["cron"] == "0 4 1 1 *"

        bad_cron = await client.put(
            f"/api/v1/triggers/{trigger_id}", json={"config": {"cron": "99 99 31 13 9"}}
        )
        assert bad_cron.status_code == 422, bad_cron.text

        bad_tz = await client.put(
            f"/api/v1/triggers/{trigger_id}", json={"config": {"timezone": "Mars/Olympus"}}
        )
        assert bad_tz.status_code == 422, bad_tz.text

        stored = (await client.get(f"/api/v1/triggers/{trigger_id}")).json()
        assert stored["config"]["cron"] == "0 4 1 1 *"
        assert stored["config"]["timezone"] == "America/Chicago"
    finally:
        await client.delete(f"/api/v1/triggers/{trigger_id}")


class _RecordingScheduler:
    """Records the scheduler calls the router makes — the real one is a started APScheduler."""

    def __init__(self) -> None:
        self.jobs: dict = {}
        self.calls: list = []

    def add_job(self, *, trigger_id, workflow_id, cron_expression, timezone="UTC",
                enabled=True, callback=None) -> bool:
        self.calls.append(("add_job", trigger_id, cron_expression, timezone, enabled, workflow_id))
        self.jobs[trigger_id] = {
            "trigger": f"cron[{cron_expression} {timezone}]",
            "paused": not enabled,
            "workflow_id": workflow_id,
        }
        return True

    def get_job_info(self, trigger_id):
        job = self.jobs.get(trigger_id)
        return dict(job) if job else None

    def pause_job(self, trigger_id) -> bool:
        self.calls.append(("pause_job", trigger_id))
        if trigger_id not in self.jobs:
            return False
        self.jobs[trigger_id]["paused"] = True
        return True

    def remove_job(self, trigger_id) -> bool:
        self.calls.append(("remove_job", trigger_id))
        self.jobs.pop(trigger_id, None)
        return True


@pytest.mark.anyio
async def test_update_rearms_the_scheduler_with_the_edited_schedule(client: AsyncClient, monkeypatch) -> None:
    """PUT is how the modal and Exa edit a schedule, and it never touched the scheduler: the
    edit was stored and read back as VERIFIED while the running job kept the old cron until a
    restart or a deactivate/activate. The update now re-arms the one job it touched — the new
    cron, `enabled` pausing/resuming it, `is_active: false` pausing it, and a type change away
    from `schedule` removing it."""
    from app.workflows.api import triggers_router as mod

    fake = _RecordingScheduler()
    monkeypatch.setattr(mod, "get_scheduler", lambda: fake)

    trigger_id = f"cron-probe-{uuid.uuid4().hex[:8]}"
    body = _create_body(trigger_id, "0 4 1 1 *")
    body["is_active"] = True
    body["config"]["enabled"] = True
    created = await client.post("/api/v1/triggers", json=body)
    assert created.status_code == 200, created.text

    try:
        assert fake.jobs[trigger_id]["paused"] is False
        assert "0 4 1 1 * UTC" in fake.jobs[trigger_id]["trigger"]

        edited = await client.put(
            f"/api/v1/triggers/{trigger_id}", json={"config": {"cron": "30 4 1 1 *"}}
        )
        assert edited.status_code == 200, edited.text
        assert "30 4 1 1 * UTC" in fake.jobs[trigger_id]["trigger"], fake.jobs[trigger_id]
        # the merged config kept the timezone and enabled flag — the re-arm carries them
        assert fake.calls[-1] == ("add_job", trigger_id, "30 4 1 1 *", "UTC", True, "agent-hello")

        disabled = await client.put(
            f"/api/v1/triggers/{trigger_id}", json={"config": {"enabled": False}}
        )
        assert disabled.status_code == 200, disabled.text
        assert fake.jobs[trigger_id]["paused"] is True

        enabled = await client.put(
            f"/api/v1/triggers/{trigger_id}", json={"config": {"enabled": True}}
        )
        assert enabled.status_code == 200, enabled.text
        assert fake.jobs[trigger_id]["paused"] is False

        inactive = await client.put(
            f"/api/v1/triggers/{trigger_id}", json={"is_active": False}
        )
        assert inactive.status_code == 200, inactive.text
        assert fake.jobs[trigger_id]["paused"] is True
        assert fake.calls[-1] == ("pause_job", trigger_id)

        active = await client.put(
            f"/api/v1/triggers/{trigger_id}", json={"is_active": True}
        )
        assert active.status_code == 200, active.text
        assert fake.jobs[trigger_id]["paused"] is False

        # a name-only edit touches no job
        calls_before = len(fake.calls)
        renamed = await client.put(
            f"/api/v1/triggers/{trigger_id}", json={"name": "Renamed probe"}
        )
        assert renamed.status_code == 200, renamed.text
        assert len(fake.calls) == calls_before, fake.calls[calls_before:]

        retyped = await client.put(
            f"/api/v1/triggers/{trigger_id}",
            json={"trigger_type": "webhook", "config": {"endpoint": "/x"}},
        )
        assert retyped.status_code == 200, retyped.text
        assert trigger_id not in fake.jobs
        assert fake.calls[-1] == ("remove_job", trigger_id)
    finally:
        await client.delete(f"/api/v1/triggers/{trigger_id}")

