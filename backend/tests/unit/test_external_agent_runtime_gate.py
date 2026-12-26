"""The runtime gate on the Exa socket: a missing runtime is a STATE, not a spawn retry.

Measured on `express-3` (minimal clean-room clone, no ACP runtime), 2026-12-17: after Activate Exa
returned `runnable: false` with the honest reason ("'hermes' is not on PATH…"), the page's
socket spawned against a binary that does not exist — `External agent spawn: HERMES_HOME=…`
every few seconds for ~80 s — because the router tried `client.start()` and the page
reconnected on the error frame. The probe already knew the answer.

The rule these tests pin: the router asks `probe_runnable` BEFORE spawning. A blocked probe
answers `{"type": "status", "status": "unrunnable", "message": <reason>}` once and closes,
with nothing spawned; a clear probe lets the normal `connecting` → `ready` handshake through.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

import app.api.v1.external_agent_router as rtr
from app.api.v1.external_agent_router import router as external_agent_router

app = FastAPI()
app.include_router(external_agent_router)


class GateClient:
    """A client whose `start()` must never run in the blocked case — and records it if it does."""

    def __init__(self, becomes_ready: bool = False):
        self.ready = False
        self.connected = False
        self.session_id = None
        self.started = 0
        self._becomes_ready = becomes_ready

    async def start(self) -> None:
        self.started += 1
        if not self._becomes_ready:
            # the real client would spawn here and fail on the missing binary
            raise AssertionError("start() was called although the probe said the runtime is missing")
        self.ready = True
        self.connected = True
        self.session_id = "gate-session-1"


def _patch(monkeypatch, blocked_reason: str | None, client: GateClient):
    import app.domain.external_agent as domain

    async def _fake_get_config(_db):
        return domain.ExternalAgentConfig(enabled=True, command="hermes acp")

    async def _fake_db():
        yield None

    monkeypatch.setattr(rtr, "get_config", _fake_get_config)
    monkeypatch.setattr(rtr, "_db", _fake_db)
    monkeypatch.setattr(rtr, "probe_runnable", lambda cfg: blocked_reason)
    monkeypatch.setattr(rtr, "get_acp_client", lambda *a, **k: client)


def test_a_missing_runtime_answers_unrunnable_once_and_spawns_nothing(monkeypatch):
    client = GateClient(becomes_ready=False)
    reason = "'hermes' is not on PATH — Exa runs on an external agent runtime"
    _patch(monkeypatch, reason, client)

    with TestClient(app) as tc:
        with tc.websocket_connect("/external-agent/ws") as ws:
            ev = ws.receive_json()
            assert ev["type"] == "status"
            assert ev["status"] == "unrunnable", ev
            assert ev["message"] == reason
            # the state is terminal: the router closes instead of leaving the socket to the
            # page's reconnect/backoff loop
            with pytest.raises(WebSocketDisconnect):
                ws.receive_json()

    assert client.started == 0, "nothing may be spawned when the probe says the runtime is missing"


def test_a_runnable_probe_lets_the_normal_handshake_through(monkeypatch):
    """The negative control: the gate must not block a runtime that IS here."""
    client = GateClient(becomes_ready=True)
    _patch(monkeypatch, None, client)

    with TestClient(app) as tc:
        with tc.websocket_connect("/external-agent/ws") as ws:
            first = ws.receive_json()
            second = ws.receive_json()
            assert first == {"type": "status", "status": "connecting"}
            assert second == {
                "type": "status",
                "status": "ready",
                "sessionId": "gate-session-1",
            }
    assert client.started == 1
