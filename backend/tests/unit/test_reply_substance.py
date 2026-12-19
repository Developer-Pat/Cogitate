"""A REPLY OF BLANKS IS NOT AN ANSWER (2026-12-17, B2).

Measured live (session 253, `inclusionai/ling-3.0-flash` via OpenRouter): the final call returned
*"Let me pull in a few more…"* + 4,656 newline characters (4,779 chars, 123 non-whitespace, no tool
calls, finish_reason=stop) and it was saved and rendered as the answer — the bubble showed the
caption and the blanks.

Two rules are pinned:

1. `has_visible_answer` (domain/chat/reply_substance.py) is the ONE test — short replies are
   answers whatever their length; a long body (>200 chars) that is >95% whitespace is not.
2. The stream wrapper flags such a reply as an EMPTY completion, so the loop retries once — the
   retry SUPERSEDES what the bubble holds (a `replace` delta) — and when the retry is blank too the
   turn falls back to a plain answer instead of saving the blanks.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.domain.chat.reply_substance import has_visible_answer

# The measured degeneration, verbatim in shape: a caption followed by thousands of newlines.
DEGENERATE = "Let me pull in a few more…" + ("\n" * 4656)


class _StubChunk:
    def __init__(self, content="", finish_reason=None):
        self.choices = [
            SimpleNamespace(
                delta=SimpleNamespace(
                    content=content, tool_calls=None,
                    reasoning="", reasoning_content="",
                ),
                finish_reason=finish_reason,
            )
        ]
        self.usage = None


class _StubStream:
    def __init__(self, chunks):
        self._chunks = list(chunks)

    def __aiter__(self):
        self._it = iter(self._chunks)
        return self

    async def __anext__(self):
        try:
            return next(self._it)
        except StopIteration:
            raise StopAsyncIteration


def _force_route(monkeypatch, route_name: str):
    from app.services.cognitive_pipeline.conduit import ConduitDecision, Route

    monkeypatch.setattr(
        "app.services.cognitive_pipeline.conduit.conduit_route",
        lambda **kwargs: ConduitDecision(route=getattr(Route, route_name), reason="forced"),
    )


async def _make_agent(session):
    from app.infrastructure.database.models import Agent

    agent = Agent(
        name="Substance Test Agent", provider="deepseek", model="deepseek-v4-flash",
        system_prompt="You are a test agent.", is_active=True,
    )
    session.add(agent)
    await session.commit()
    await session.refresh(agent)
    return agent


def _request(agent):
    return SimpleNamespace(
        agent_id=agent.id, message="what colour is the sky?",
        session_id=None, attachment_ids=None, generate_title=False,
    )


async def _saved_assistant_contents(session, agent) -> list[str]:
    """Assistant rows of THIS test's own session only (the sandbox copies the live database)."""
    from app.infrastructure.database.models import ChatMessage, ChatSession

    session_id = (
        await session.execute(
            select(ChatSession.id)
            .where(ChatSession.agent_id == agent.id)
            .order_by(ChatSession.id.desc())
        )
    ).scalars().first()
    return list(
        (
            await session.execute(
                select(ChatMessage.content).where(
                    ChatMessage.session_id == session_id,
                    ChatMessage.role == "assistant",
                )
            )
        ).scalars().all()
    )


def _replace_frames(frames: list[str]) -> int:
    return sum(1 for f in frames if '"replace": true' in f)


class TestHasVisibleAnswer:
    def test_nothing_or_blanks_is_not_an_answer(self):
        assert has_visible_answer("") is False
        assert has_visible_answer(None) is False
        assert has_visible_answer("   \n\n\t  \n") is False

    def test_short_replies_are_answers(self):
        assert has_visible_answer("Blue.") is True
        assert has_visible_answer("Yes") is True
        assert has_visible_answer("  short answer  ") is True

    def test_the_measured_degeneration_is_not_an_answer(self):
        assert has_visible_answer(DEGENERATE) is False

    def test_a_normal_long_answer_survives(self):
        report = (
            "## Forecast\n\n"
            "| Day | Temp |\n|-----|------|\n"
            + "| Mon | 71F |\n" * 20
        )
        assert len(report) > 200
        assert has_visible_answer(report) is True

    def test_an_indented_code_block_survives(self):
        code = "```python\n" + "".join(f"{'    ' * 2}value = compute({i})\n" for i in range(10)) + "```"
        assert len(code) > 200
        assert has_visible_answer(code) is True


class TestTheTurn:
    @pytest.mark.anyio
    async def test_a_blank_reply_is_retried_and_replaced(self, test_session, monkeypatch) -> None:
        from app.api.v1.chat import llm_utils
        from app.api.v1.chat import router as mod
        from app.domain.chat.services import ChatService

        agent = await _make_agent(test_session)
        calls: list = []

        async def fake_completion(**kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                return _StubStream([
                    _StubChunk(content=DEGENERATE),
                    _StubChunk(finish_reason="stop"),
                ])
            return _StubStream([
                _StubChunk(content="Blue — Rayleigh scattering prefers short wavelengths."),
                _StubChunk(finish_reason="stop"),
            ])

        monkeypatch.setattr(llm_utils, "acompletion_with_retry", fake_completion)
        _force_route(monkeypatch, "SHALLOW")

        frames = [
            c async for c in mod.generate_stream(_request(agent), ChatService(test_session))
        ]

        assert len(calls) == 2, "the blank pass is retried ONCE"
        assert _replace_frames(frames) == 1, "the retry must clear the blank reply in the bubble"
        saved = await _saved_assistant_contents(test_session, agent)
        assert len(saved) == 1
        assert saved[0].startswith("Blue"), saved[0][:80]
        assert not [f for f in frames if "empty_guard" in f]

    @pytest.mark.anyio
    async def test_when_the_retry_is_blank_too_the_turn_answers_plainly(
        self, test_session, monkeypatch
    ) -> None:
        """The blanks are never saved: the fallback (tools withheld) supplies the answer."""
        from app.api.v1.chat import llm_utils
        from app.api.v1.chat import router as mod
        from app.domain.chat.services import ChatService

        agent = await _make_agent(test_session)
        calls: list = []

        async def fake_completion(**kwargs):
            calls.append(kwargs)
            if kwargs.get("stream") is False:
                return SimpleNamespace(
                    choices=[SimpleNamespace(
                        message=SimpleNamespace(content="Blue — a direct answer, no tools."),
                    )],
                    usage=None,
                )
            assert len(calls) <= 2
            return _StubStream([
                _StubChunk(content=DEGENERATE),
                _StubChunk(finish_reason="stop"),
            ])

        monkeypatch.setattr(llm_utils, "acompletion_with_retry", fake_completion)
        _force_route(monkeypatch, "SHALLOW")

        frames = [
            c async for c in mod.generate_stream(_request(agent), ChatService(test_session))
        ]

        assert len(calls) == 3, "two blank streamed passes + one plain fallback"
        saved = await _saved_assistant_contents(test_session, agent)
        assert len(saved) == 1
        assert saved[0].strip() == "Blue — a direct answer, no tools."

    @pytest.mark.anyio
    async def test_the_response_request_shape_is_unchanged_by_the_rule(
        self, test_session, monkeypatch
    ) -> None:
        """A short normal answer is NOT retried (the rule must not eat real replies)."""
        from app.api.v1.chat import llm_utils
        from app.api.v1.chat import router as mod
        from app.domain.chat.services import ChatService

        agent = await _make_agent(test_session)
        calls: list = []

        async def fake_completion(**kwargs):
            calls.append(kwargs)
            return _StubStream([
                _StubChunk(content="Blue."),
                _StubChunk(finish_reason="stop"),
            ])

        monkeypatch.setattr(llm_utils, "acompletion_with_retry", fake_completion)
        _force_route(monkeypatch, "SHALLOW")

        frames = [
            c async for c in mod.generate_stream(_request(agent), ChatService(test_session))
        ]

        assert len(calls) == 1
        assert _replace_frames(frames) == 0
        saved = await _saved_assistant_contents(test_session, agent)
        assert saved == ["Blue."]
        assert any('"done": true' in f for f in frames)
