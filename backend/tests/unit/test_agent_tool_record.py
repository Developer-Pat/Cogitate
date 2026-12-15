"""The per-agent tool record — the per-turn tool numbers rolled up per agent.

`AgentService.tool_record_for_agents` reads the assistant rows the chat path
saves (`chat_messages.metadata.tool_call_summary`, `tools_offered`) through
`chat_sessions.agent_id`. These tests pin the roll-up arithmetic, the two
"not recorded" shapes (a missing denominator is not a zero offer; an agent with
no recorded turn is absent, not a zero record), and the join's boundaries.
"""

from __future__ import annotations

from datetime import datetime

import pytest

from app.domain.agents.services import AgentService


def _summary(
    *,
    total_calls: int = 0,
    attempts: int | None = None,
    blocked: int = 0,
    failures: int = 0,
    failures_by_type: dict | None = None,
    failures_unnamed: int = 0,
) -> dict:
    return {
        "total_calls": total_calls,
        "attempts": total_calls + blocked if attempts is None else attempts,
        "blocked": blocked,
        "blocked_by_tool": {"file_info": blocked} if blocked else {},
        "failures": failures,
        "failures_by_type": dict(failures_by_type or {}),
        "failures_unnamed": failures_unnamed,
        "calls_by_tool": {},
        "consecutive_counts": {},
        "recent_calls": [],
    }


async def _seed(test_session, name: str):
    from app.infrastructure.database.models import Agent

    agent = Agent(
        name=name, provider="openrouter", model="deepseek-v4-flash",
        is_active=True,
    )
    test_session.add(agent)
    await test_session.commit()
    await test_session.refresh(agent)
    return agent


async def _session(test_session, agent_id):
    from app.infrastructure.database.models import ChatSession

    session = ChatSession(agent_id=agent_id, title="tool record session")
    test_session.add(session)
    await test_session.commit()
    await test_session.refresh(session)
    return session


async def _message(test_session, session_id, meta, *, role="assistant", content="x", created_at=None):
    from app.infrastructure.database.models import ChatMessage

    message = ChatMessage(
        session_id=session_id, role=role, content=content, meta=meta,
        **({"created_at": created_at} if created_at is not None else {}),
    )
    test_session.add(message)
    await test_session.commit()
    return message


@pytest.mark.anyio
async def test_the_record_rolls_up_over_the_agents_turns(test_session):
    agent = await _seed(test_session, "Tool Record Agent")
    session = await _session(test_session, agent.id)

    await _message(
        test_session, session.id,
        {
            "tool_call_summary": _summary(
                total_calls=3, blocked=1, failures=2,
                failures_by_type={"not_found": 1}, failures_unnamed=1,
            ),
            "tools_offered": 4,
        },
        created_at=datetime(2026, 12, 1, 10, 0, 0),
    )
    await _message(
        test_session, session.id,
        {
            "tool_call_summary": _summary(
                total_calls=2, blocked=0, failures=1,
                failures_by_type={"not_found": 1, "CapabilityError": 1},
            ),
            "tools_offered": 0,
        },
        created_at=datetime(2026, 12, 1, 11, 0, 0),
    )

    record = (await AgentService(db=test_session).tool_record_for_agents([agent]))[agent.id]

    assert record.turns == 2
    assert record.turns_offers_recorded == 2
    assert record.turns_offered == 1, "only the turn with tools_offered > 0 was offered tools"
    assert record.calls == 5
    assert record.blocked == 1
    assert record.attempts == 6
    assert record.failures == 3
    assert record.failures_by_type == {"not_found": 2, "CapabilityError": 1}
    assert record.failures_unnamed == 1
    assert record.last_at == datetime(2026, 12, 1, 11, 0, 0), "the newest recorded turn is the date"


@pytest.mark.anyio
async def test_a_turn_without_the_denominator_is_not_recorded_not_zero(test_session):
    """Older rows carry `tool_call_summary` but no `tools_offered` — absence is
    counted in `turns_offers_recorded`, never read as a zero offer."""
    agent = await _seed(test_session, "Legacy Tool Record Agent")
    session = await _session(test_session, agent.id)

    await _message(test_session, session.id, {"tool_call_summary": _summary(total_calls=2)})

    record = (await AgentService(db=test_session).tool_record_for_agents([agent]))[agent.id]

    assert record.turns == 1
    assert record.turns_offers_recorded == 0
    assert record.turns_offered == 0
    assert record.calls == 2


@pytest.mark.anyio
async def test_an_agent_with_no_recorded_turn_is_absent_not_a_zero_record(test_session):
    agent = await _seed(test_session, "Quiet Tool Record Agent")
    session = await _session(test_session, agent.id)
    await _message(test_session, session.id, {"reasoning": "no tools in play"})

    records = await AgentService(db=test_session).tool_record_for_agents([agent])

    assert agent.id not in records, "a zero record would read as a measured zero"


@pytest.mark.anyio
async def test_the_join_does_not_bleed_between_agents_or_agentless_sessions(test_session):
    mine = await _seed(test_session, "Mine Tool Record Agent")
    other = await _seed(test_session, "Other Tool Record Agent")
    my_session = await _session(test_session, mine.id)
    other_session = await _session(test_session, other.id)
    agentless = await _session(test_session, None)

    await _message(test_session, my_session.id, {"tool_call_summary": _summary(total_calls=1), "tools_offered": 1})
    await _message(test_session, other_session.id, {"tool_call_summary": _summary(total_calls=9, failures=9), "tools_offered": 2})
    await _message(test_session, agentless.id, {"tool_call_summary": _summary(total_calls=5), "tools_offered": 3})
    # a user row carrying the same keys is never a turn's tool record
    await _message(test_session, my_session.id, {"tool_call_summary": _summary(total_calls=4), "tools_offered": 1}, role="user")

    records = await AgentService(db=test_session).tool_record_for_agents([mine])

    assert set(records) == {mine.id}
    assert records[mine.id].calls == 1
    assert records[mine.id].turns == 1
    assert records[mine.id].failures == 0


@pytest.mark.anyio
async def test_an_empty_agent_list_reads_nothing(test_session):
    assert await AgentService(db=test_session).tool_record_for_agents([]) == {}
