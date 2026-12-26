"""A runtime that cannot start says SO, in one frame, and the socket ends.

THE LIVE FAILURE (2026-12-12, the install target). A prompt produced:

    status {"status": "ready", "sessionId": null}
    status {"status": "error", "message": "call start() first"}
    (nothing for 90 seconds)

The first frame was a lie (no session), the second was an internal contract
string, and the page dropped it — so "Exa is not answering" had no cause on
screen anywhere. The client now CLOSES a failed start (`services.AcpClient.start`)
and the router reports what failed in the same frame it ends the turn on.

These tests drive the REAL router over a fake subprocess that answers
`initialize` and then goes silent on `session/new` — the cold-start timeout,
reproduced deterministically by shrinking the window.
"""

import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import app.api.v1.external_agent_router as rtr
from app.api.v1.external_agent_router import router as external_agent_router
from app.domain.external_agent import AcpClient

app = FastAPI()
app.include_router(external_agent_router)

DEAF_ACP = r"""
import json, sys

def send(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()

for line in sys.stdin:
    msg = json.loads(line)
    if msg["method"] == "initialize":
        send({"jsonrpc": "2.0", "id": msg["id"], "result": {}})
    elif msg["method"] == "session/new":
        pass  # the cold-start silence
    elif msg["method"] == "session/close":
        break
"""


def _patch(monkeypatch, client):
    import app.domain.external_agent as domain

    monkeypatch.setattr(rtr, "get_acp_client", lambda *a, **k: client)
    monkeypatch.setattr(domain, "get_acp_client", lambda *a, **k: client)

    async def _fake_get_config(_db):
        return domain.ExternalAgentConfig(enabled=True)

    async def _fake_db():
        yield None

    monkeypatch.setattr(rtr, "get_config", _fake_get_config)
    monkeypatch.setattr(rtr, "_db", _fake_db)
    monkeypatch.setattr(
        "app.domain.external_agent.activation.pre_turn_refusal", lambda *a, **k: None
    )
    # THE RUNTIME GATE (2026-12-17) is the SAME KIND of machine read: the WS asks
    # `probe_runnable` before spawning and answers `unrunnable` when the configured
    # command is not on PATH — true on a developer box, false on every runner. The
    # fake client IS the agent, so the probe is neutralised here; its own facts are
    # pinned in test_external_agent_runtime_gate.py / test_exa_inactive.py.
    monkeypatch.setattr(
        "app.api.v1.external_agent_router.probe_runnable", lambda *a, **k: None
    )


def _statuses(ws, count: int, timeout: float = 5.0) -> list[dict]:
    seen: list[dict] = []
    end = time.time() + timeout
    while len(seen) < count and time.time() < end:
        ev = ws.receive_json()
        if ev.get("type") == "status":
            seen.append(ev)
    return seen


def test_a_start_that_never_gets_a_session_reports_why_and_closes(monkeypatch, tmp_path):
    from app.domain.external_agent import services

    monkeypatch.setattr(services, "SESSION_NEW_TIMEOUT_SECONDS", 0.5)
    script = tmp_path / "deaf_acp.py"
    script.write_text(DEAF_ACP, encoding="utf-8")
    client = AcpClient(command=["python3", str(script)], cwd=str(tmp_path))
    _patch(monkeypatch, client)

    with TestClient(app) as tc:
        with tc.websocket_connect("/external-agent/ws") as ws:
            first, second = _statuses(ws, 2)
            assert first["status"] == "connecting", first
            assert second["status"] == "error", second
            message = second.get("message", "")
            assert "did not finish starting" in message, message
            assert "sessionId" not in message.lower(), "no internal detail in the sentence"
            assert "call start() first" not in message

    # the client must be left CLOSED — the next socket respawns instead of
    # reusing a live process with no session
    assert client.connected is False
    assert client.ready is False
