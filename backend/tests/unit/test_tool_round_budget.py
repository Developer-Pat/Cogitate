"""THE VISIBLE ROUND BUDGET — the model is told how many tool rounds a turn has, every round.

The failure mode this file exists to prevent: `turn_config.LOOP_ROUNDS` bounded the turn while
nothing in the conversation said so. A live beat-buildout (Cuba, session 5) spent all 5 rounds on
probing and filing, stopped one artefact short of the checklist, and only then said it ran out.
The fix is one `[System: ...]` line appended after each round's tool results
(`turn_config.tool_round_notice`), so the model can batch its calls and choose what not to do.

These drive the REAL `generate_stream` with the tool runner stubbed (the `test_answer_pass.py`
harness), so the claim is pinned on the messages the provider was actually sent.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from app.services.cognitive_pipeline import turn_config


class _StubChunk:
    def __init__(self, content="", finish_reason=None, tool_calls=None, usage=None):
        self.choices = [
            SimpleNamespace(
                delta=SimpleNamespace(
                    content=content, tool_calls=tool_calls,
                    reasoning="", reasoning_content="",
                ),
                finish_reason=finish_reason,
            )
        ]
        self.usage = usage


class _StubStream:
    def __init__(self, chunks):
        self._chunks = chunks

    def __aiter__(self):
        self._it = iter(self._chunks)
        return self

    async def __anext__(self):
        try:
            return next(self._it)
        except StopIteration:
            raise StopAsyncIteration


def _tool_call(path: str):
    """Different arguments each round — the guard blocks the fourth identical call in a row."""
    return [SimpleNamespace(
        index=0, id="call_1",
        function=SimpleNamespace(name="file_info", arguments=json.dumps({"path": path})),
    )]


def test_the_notice_counts_down_and_names_the_last_round():
    """The sentence carries the numbers and what happens when they run out."""
    first = turn_config.tool_round_notice(1, 5)
    assert "round 1 of 5" in first
    assert "4 rounds left" in first
    assert "one final answer with no tools" in first

    penultimate = turn_config.tool_round_notice(4, 5)
    assert "round 4 of 5" in penultimate
    assert "1 round left" in penultimate, "the singular form is the one a reader notices"

    last = turn_config.tool_round_notice(5, 5)
    assert "round 5 of 5" in last
    assert "the last round of this turn" in last
    assert "No more tool calls run after this one" in last


def test_the_notice_names_the_loops_own_number():
    """The total said to the model is the loop's constant, not a second copy."""
    text = turn_config.tool_round_notice(1, turn_config.loop_rounds())
    assert f"round 1 of {turn_config.loop_rounds()}" in text


async def _make_agent(test_session, name="Round Budget Agent"):
    from app.infrastructure.database.models import Agent

    agent = Agent(
        name=name, provider="deepseek", model="deepseek-v4-flash",
        system_prompt="You are a test agent.", is_active=True,
    )
    test_session.add(agent)
    await test_session.commit()
    await test_session.refresh(agent)
    return agent


def _stub_tool_runner(monkeypatch, mod):
    from app.domain.tools.execution_service import ToolExecutionResult

    async def fake_execute_tool_calls(**kwargs):
        return [
            ToolExecutionResult(
                success=True, tool_slug="file_info", tool_name=tc["name"],
                result=f"{tc.get('parsed_arguments', {}).get('path', '?')}: 12 bytes",
                call_id=tc.get("id") or "call_1",
            )
            for tc in kwargs.get("tool_calls", [])
        ]

    monkeypatch.setattr(mod, "execute_tool_calls", fake_execute_tool_calls)


def _force_route(monkeypatch, route_name: str):
    from app.services.cognitive_pipeline.conduit import ConduitDecision, Route

    route = getattr(Route, route_name)
    monkeypatch.setattr(
        "app.services.cognitive_pipeline.conduit.conduit_route",
        lambda **kwargs: ConduitDecision(route=route, reason="forced for the test"),
    )


@pytest.mark.anyio
async def test_every_round_tells_the_model_where_it_is_in_the_budget(
    test_session, monkeypatch,
):
    """Round 1's request carries no notice (nothing has run yet); every later one carries the
    notice for the round that just finished, counting up to the loop's own number."""
    from app.api.v1.chat import llm_utils
    from app.api.v1.chat import router as mod
    from app.domain.chat.services import ChatService

    rounds = turn_config.loop_rounds()
    agent = await _make_agent(test_session)
    calls: list = []

    async def fake_completion(**kwargs):
        calls.append(kwargs)
        if len(calls) <= rounds:
            return _StubStream([
                _StubChunk(finish_reason="tool_calls", tool_calls=_tool_call(f"f{len(calls)}.txt")),
            ])
        return _StubStream([
            _StubChunk(content="Done with what I had."),
            _StubChunk(finish_reason="stop"),
        ])

    monkeypatch.setattr(llm_utils, "acompletion_with_retry", fake_completion)
    _stub_tool_runner(monkeypatch, mod)
    _force_route(monkeypatch, "SHALLOW")

    request = SimpleNamespace(
        agent_id=agent.id, message="read every file and summarise", session_id=None,
        attachment_ids=None, generate_title=False,
    )

    _ = [chunk async for chunk in mod.generate_stream(request, ChatService(test_session))]

    # Round 1: no notice — the model has not run a round yet.
    first_messages = calls[0]["messages"]
    assert not any("Tool round" in str(m.get("content", "")) for m in first_messages), (
        "round 1 was told a round budget before any round had run"
    )

    # Round n+1's request ends with the notice for round n ("Tool round n of ROUNDS").
    for i in range(1, rounds):
        last = calls[i]["messages"][-1]
        expected = f"Tool round {i} of {rounds}"
        assert last.get("role") == "user" and expected in str(last.get("content")), (
            f"round {i + 1}'s request did not end with its budget line: {last}"
        )

    # Each round adds exactly ONE notice; the answer pass sees the LAST-round notice.
    final_messages = calls[-1]["messages"]
    notices = [m for m in final_messages if "Tool round" in str(m.get("content", ""))]
    assert len(notices) == rounds, (
        f"expected one budget line per executed round, got {len(notices)}"
    )
    assert f"Tool round {rounds} of {rounds} — the last round of this turn" in "\n".join(
        str(m.get("content", "")) for m in notices
    )
