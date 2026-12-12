"""A deliberate refusal must not be logged as a database failure.

WHAT THIS PINS (2026-12-12, reported by Exa from the install target). Both
session dependency generators caught `Exception` around `yield`, so an endpoint
raising 400/404/409 ON PURPOSE was logged as

    get_db_session: commit failed, rolling back — txn_state=…, close_state=…
    Traceback … fastapi.exceptions.HTTPException: 409: Speech is switched off.

— a database failure signal for a request that never touched the database, with
twenty lines of traceback pointing at database.py. Measured in the box's console
log at 06:41:28 that morning. It corrupts the error signal for anyone reading the
log, and it had already misled a diagnosis.

The rollback STAYS (a refused request must not commit); only the warning goes.
The second test is the control: a real failure still says so.
"""

from __future__ import annotations

import logging

import pytest
from fastapi import HTTPException

from app.core.database import get_db_session, get_documents_session

LOGGER = "app.core.database"


def _warnings(caplog) -> list[str]:
    return [
        r.getMessage()
        for r in caplog.records
        if r.levelno >= logging.WARNING and "commit failed" in r.getMessage()
    ]


@pytest.mark.asyncio
async def test_a_deliberate_refusal_is_not_a_database_failure(caplog):
    gen = get_db_session()
    await anext(gen)  # the dependency yields a REAL session from the test database

    with caplog.at_level(logging.WARNING, logger=LOGGER):
        with pytest.raises(HTTPException):
            await gen.athrow(HTTPException(status_code=409, detail="Speech is switched off."))

    assert _warnings(caplog) == [], (
        "a deliberate 4xx was logged as a commit failure — the exact signal "
        "corruption the fix removes"
    )


@pytest.mark.asyncio
async def test_the_documents_session_follows_the_same_rule(caplog):
    gen = get_documents_session()
    await anext(gen)

    with caplog.at_level(logging.WARNING, logger=LOGGER):
        with pytest.raises(HTTPException):
            await gen.athrow(HTTPException(status_code=404, detail="no such document"))

    assert _warnings(caplog) == []


@pytest.mark.asyncio
async def test_a_real_failure_still_says_so(caplog):
    """The control: silencing the refusal must not silence the defect."""
    gen = get_db_session()
    await anext(gen)

    with caplog.at_level(logging.WARNING, logger=LOGGER):
        with pytest.raises(ValueError):
            await gen.athrow(ValueError("the transaction is genuinely broken"))

    warnings = _warnings(caplog)
    assert warnings, "a real failure produced no warning at all"
    assert "get_db_session" in warnings[0]
