"""ONE TURN AT A TIME PER SESSION — the `/chat/stream` turn lock (2026-12-17, B1).

Measured on a live install: a send accepted while a turn was still streaming ran a SECOND turn
beside the first — the messages interleaved (`user, user, assistant, assistant`). The streaming
endpoint had no per-session guard; the composer's flag was the only gate, and it is React state
fed AFTER an await (and mirrored every 100 ms), so a send pressed before it rendered slipped
through. The lock (`domain/chat/turn_lock.py`) is the backend's answer:

* a second send for a session whose turn is in flight is REFUSED before any context is built or
  message persisted — an `event: error` frame of type `turn_in_progress` — and the provider is
  never asked;
* the slot is freed on every way out of the stream: a finished turn, or the client aborting
  mid-stream (the next send is accepted again).
"""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest

from app.domain.chat import turn_lock


class _StubChunk:
    """A stream chunk in the shape `_stream_llm_response` reads."""

    def __init__(self, content="", finish_reason=None):
        self.choices = [
            SimpleNamespace(
                delta=SimpleNamespace(
                    content=content, finish_reason=finish_reason,
                    tool_calls=None, reasoning="", reasoning_content="",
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


class _GatedStream:
    """A provider stream that never delivers until its gate opens — a slow model in miniature."""

    def __init__(self, gate: asyncio.Event):
        self._gate = gate

    def __aiter__(self):
        return self

    async def __anext__(self):
        await self._gate.wait()
        raise StopAsyncIteration


@pytest.fixture(autouse=True)
def _fresh_turn_locks():
    turn_lock._active_turns.clear()
    yield
    turn_lock._active_turns.clear()


@pytest.fixture
def _shallow(monkeypatch):
    """Pin the conduit's route so a reply never spawns a second (deep) pass in these tests."""
    from app.services.cognitive_pipeline.conduit import ConduitDecision, Route

    monkeypatch.setattr(
        "app.services.cognitive_pipeline.conduit.conduit_route",
        lambda **kwargs: ConduitDecision(route=Route.SHALLOW, reason="forced for the test"),
    )


async def _agent_and_session(test_session):
    from app.infrastructure.database.models import Agent, ChatSession

    agent = Agent(
        name="Turn Lock Agent", provider="deepseek", model="deepseek-v4-flash",
        system_prompt="You are a test agent.", is_active=True,
    )
    test_session.add(agent)
    await test_session.commit()
    await test_session.refresh(agent)

    session = ChatSession(title="Lock session", agent_id=agent.id)
    test_session.add(session)
    await test_session.commit()
    await test_session.refresh(session)
    return agent, session


def _request(agent, *, session_id, message="hello"):
    return SimpleNamespace(
        agent_id=agent.id, message=message, session_id=session_id,
        attachment_ids=None, generate_title=False,
    )


def _error_frames(frames: list[str]) -> list[dict]:
    return [
        json.loads(frame.split("data: ", 1)[1].strip())["error"]
        for frame in frames
        if frame.startswith("event: error")
    ]


class TestTheLock:
    def test_one_token_per_session_and_release_is_owner_only(self):
        assert turn_lock.try_acquire(7, "turn-a") is True
        assert turn_lock.try_acquire(7, "turn-b") is False
        assert turn_lock.is_active(7) is True

        turn_lock.release(7, "turn-b")  # not the holder — ignored
        assert turn_lock.is_active(7) is True

        turn_lock.release(7, "turn-a")
        assert turn_lock.is_active(7) is False
        assert turn_lock.try_acquire(7, "turn-c") is True  # free again

    def test_sessions_are_independent(self):
        assert turn_lock.try_acquire(1, "a") is True
        assert turn_lock.try_acquire(2, "b") is True


class TestTheStreamingTurn:
    @pytest.mark.anyio
    async def test_a_second_send_while_a_turn_runs_is_refused(
        self, test_session, monkeypatch
    ) -> None:
        from app.api.v1.chat import llm_utils
        from app.api.v1.chat import router as mod
        from app.domain.chat.services import ChatService

        agent, session = await _agent_and_session(test_session)

        # Someone else's turn holds the session.
        assert turn_lock.try_acquire(session.id, "the-running-turn") is True

        called: list = []

        async def fake_completion(**kwargs):
            called.append(kwargs)
            raise AssertionError("a refused second send must never reach the provider")

        monkeypatch.setattr(llm_utils, "acompletion_with_retry", fake_completion)

        frames = [
            chunk
            async for chunk in mod.generate_stream(
                _request(agent, session_id=session.id), ChatService(test_session)
            )
        ]

        errors = _error_frames(frames)
        assert len(errors) == 1, frames
        assert errors[0]["type"] == "turn_in_progress"
        assert errors[0]["session_id"] == session.id
        assert "already being generated" in errors[0]["message"]
        assert called == [], "the provider must not be asked for a refused second send"
        assert turn_lock.is_active(session.id), "the running turn keeps its slot"

    @pytest.mark.anyio
    async def test_the_slot_is_free_again_after_a_turn_finishes(
        self, test_session, monkeypatch, _shallow
    ) -> None:
        from app.api.v1.chat import llm_utils
        from app.api.v1.chat import router as mod
        from app.domain.chat.services import ChatService

        agent, session = await _agent_and_session(test_session)
        calls: list = []

        async def fake_completion(**kwargs):
            calls.append(kwargs)
            return _StubStream([
                _StubChunk(content="Ready."),
                _StubChunk(finish_reason="stop"),
            ])

        monkeypatch.setattr(llm_utils, "acompletion_with_retry", fake_completion)

        frames = [
            chunk
            async for chunk in mod.generate_stream(
                _request(agent, session_id=session.id), ChatService(test_session)
            )
        ]

        assert not [e for e in _error_frames(frames) if e["type"] == "turn_in_progress"]
        assert calls, "the accepted turn reached the provider"
        assert turn_lock.is_active(session.id) is False, "the turn freed its slot"

        # ...and the very next send in the same session is accepted.
        frames = [
            chunk
            async for chunk in mod.generate_stream(
                _request(agent, session_id=session.id, message="again"),
                ChatService(test_session),
            )
        ]
        assert not [e for e in _error_frames(frames) if e["type"] == "turn_in_progress"]
        assert len(calls) == 2

    @pytest.mark.anyio
    async def test_the_slot_is_freed_when_the_client_abandons_the_stream(
        self, test_session, monkeypatch, _shallow
    ) -> None:
        """A closed stream (Stop button, closed tab) must not leave the session locked."""
        from app.api.v1.chat import llm_utils
        from app.api.v1.chat import router as mod
        from app.domain.chat.services import ChatService

        agent, session = await _agent_and_session(test_session)
        gate = asyncio.Event()

        async def fake_completion(**kwargs):
            return _GatedStream(gate)

        monkeypatch.setattr(llm_utils, "acompletion_with_retry", fake_completion)

        async def consume() -> None:
            async for _ in mod.generate_stream(
                _request(agent, session_id=session.id), ChatService(test_session)
            ):
                pass

        task = asyncio.create_task(consume())
        for _ in range(200):
            if turn_lock.is_active(session.id):
                break
            await asyncio.sleep(0.01)
        assert turn_lock.is_active(session.id), "the turn never took the slot"

        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

        assert turn_lock.is_active(session.id) is False, "the aborted turn leaked its slot"
