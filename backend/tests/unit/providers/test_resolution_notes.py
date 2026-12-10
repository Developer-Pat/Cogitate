"""The warning-once rule — an unconfigured install says so once per capability, not 25–45 times.

A fresh install has no provider row, so every capability resolves to nothing and the resolver runs
several times per capability inside one readiness read. The old wording printed the honest
"nothing is configured" state at WARNING on every call, which reads as breakage and teaches the
reader to ignore WARNING.

Vehicle: an `embedding` capability with no candidates. The ladder skips its global-default rung by
design (an embedding's service is not the install's chat default), so it reaches "nothing resolved"
without disturbing the seeded default provider row every other test in the tier shares.

What these tests hold still:

1. Four resolutions of one capability announce ONCE (the count is the whole point — the old code
   logged four).
2. The one note says the state is pending configuration and where it is fixed, not that something
   failed.
3. Each capability gets its own note: the gate is per capability, not per process-wide silence.
4. `reset_notes()` is what re-arms it, so a green (1) cannot be some other accident.
"""
from __future__ import annotations

import logging
import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.providers import capabilities as cap
from app.domain.providers.resolution_notes import reset_notes
from app.infrastructure.database.models import Capability


def _notes(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [
        r.getMessage()
        for r in caplog.records
        if r.name == "app.domain.providers.resolution_notes" and r.levelno == logging.WARNING
    ]


async def _unconfigured(session: AsyncSession, prefix: str) -> str:
    """A capability that resolves to nothing — a row with kind=embedding and no candidates."""
    key = f"zz-unconfigured-{prefix}-{uuid.uuid4().hex[:6]}"
    session.add(Capability(key=key, label="test", kind="embedding", enabled=True))
    await session.commit()
    return key


@pytest.mark.anyio
async def test_a_rowless_install_announces_once_per_capability(
    test_session: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    """The count is the contract: four resolves, one WARNING."""
    reset_notes()
    key = await _unconfigured(test_session, "one")

    with caplog.at_level(logging.WARNING, logger="app.domain.providers.resolution_notes"):
        resolved = await cap.resolve(test_session, key)
        for _ in range(3):
            await cap.resolve(test_session, key)

    assert resolved.primary is None
    notes = _notes(caplog)
    assert len(notes) == 1, caplog.text
    assert "nothing configured yet" in notes[0]
    assert "Setup page" in notes[0]
    assert "nothing resolved" not in notes[0]


@pytest.mark.anyio
async def test_each_capability_gets_its_own_note(
    test_session: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    """One capability's silence must not hide another's absence."""
    reset_notes()
    first = await _unconfigured(test_session, "a")
    second = await _unconfigured(test_session, "b")

    with caplog.at_level(logging.WARNING, logger="app.domain.providers.resolution_notes"):
        await cap.resolve(test_session, first)
        await cap.resolve(test_session, first)
        await cap.resolve(test_session, second)

    assert len(_notes(caplog)) == 2, caplog.text


@pytest.mark.anyio
async def test_reset_re_arms_the_note(
    test_session: AsyncSession, caplog: pytest.LogCaptureFixture
) -> None:
    """The mechanism is the module's own gate — clearing it speaks again."""
    reset_notes()
    key = await _unconfigured(test_session, "reset")

    with caplog.at_level(logging.WARNING, logger="app.domain.providers.resolution_notes"):
        await cap.resolve(test_session, key)
        reset_notes()
        await cap.resolve(test_session, key)

    assert len(_notes(caplog)) == 2, caplog.text
