"""The sync-status read must answer for a provider that HAS a schedule.

SQLite hands back a NAIVE datetime for a tz-aware column (the offset is dropped on the way in), so
comparing a stored `next_sync_at` against `datetime.now(UTC)` raised `TypeError: can't compare
offset-naive and offset-aware datetimes`. The status endpoint answered 500 for exactly the providers
a reader cares about — the ones with a schedule — while the no-schedule path answered 200. The
frontend then dressed the 500 up as "idle", so a working install and a broken read looked the same.
"""

from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import cast

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.providers.scheduler import ModelSyncScheduler


class _Result:
    def __init__(self, value):
        self._value = value

    def scalar_one_or_none(self):
        return self._value

    def scalars(self):
        return self

    def all(self):
        return [self._value] if self._value is not None else []


class _ScriptedSession:
    """Answers the method's two reads in order: the provider, then its schedule row."""

    def __init__(self, provider, schedule):
        self._answers = [_Result(provider), _Result(schedule)]

    async def execute(self, _query):
        return self._answers.pop(0)


def _row(**overrides):
    now_naive = datetime.utcnow()
    fields = dict(
        provider_id=2,
        sync_interval_hours=168,
        last_sync_at=now_naive - timedelta(hours=1),
        next_sync_at=now_naive + timedelta(days=6),
        sync_enabled=True,
        last_sync_status="success",
    )
    fields.update(overrides)
    return SimpleNamespace(**fields)


async def _status(provider, schedule, provider_id: int):
    """Run the read against the scripted session (cast: the method only calls `execute`)."""
    session = cast(AsyncSession, _ScriptedSession(provider, schedule))
    return await ModelSyncScheduler().get_sync_status(session, provider_id)


@pytest.mark.anyio
async def test_an_enabled_schedule_is_read_as_ok():
    provider = SimpleNamespace(id=2, name="openrouter")
    schedule = _row()

    status = await _status(provider, schedule, 2)

    assert status.status in {"ok", "pending"}
    assert "not" not in status.message.lower() or status.status == "ok"


@pytest.mark.anyio
async def test_an_overdue_enabled_schedule_reads_pending():
    provider = SimpleNamespace(id=2, name="openrouter")
    schedule = _row(next_sync_at=datetime.utcnow() - timedelta(minutes=5))

    status = await _status(provider, schedule, 2)

    assert status.status == "pending"


@pytest.mark.anyio
async def test_a_disabled_schedule_reads_disabled():
    provider = SimpleNamespace(id=2, name="openrouter")
    schedule = _row(sync_enabled=False)

    status = await _status(provider, schedule, 2)

    assert status.status == "disabled"


@pytest.mark.anyio
async def test_no_schedule_reads_not_configured():
    provider = SimpleNamespace(id=3, name="deepseek")

    status = await _status(provider, None, 3)

    assert status.status == "not_configured"
