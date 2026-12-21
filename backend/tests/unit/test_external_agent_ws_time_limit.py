"""A time-limited turn reports its REASON once — never "time limit" and then "Stopped."

THE DEFECT AND ITS FIX (2026-12-12, `9572daf`). `_stream_run` sent the `time_limit`
status and then set `cancelled_reported` so the halt's own `cancelled` report would be
suppressed — but the assignment was missing `nonlocal`, so it wrote a LOCAL and the
outer flag stayed False. The panel showed "Reached the Ns time limit — the run was
stopped" and, a moment later, "⏹ Stopped." — two messages for one stop. The fix is one
keyword, and it shipped with no control run: this file is the pin.

WHY IT NEEDS THE WS HARNESS, and not a unit test of the stream: the suppression is a
CLOSURE shared by three actors — the stream loop, `_halt_agent` and `_nuke_agent` — so
the only honest exercise drives a real turn through the router: a fake `hermes acp`
that streams a chunk every 0.2 s (so the turn outlives a 1 s cap), the cap firing
mid-stream, and the halt path that follows.

THE FAKE ANSWERS THE PROMPT WHEN IT IS CANCELLED, which is what the real adapter does
for a cooperative agent (`stopReason: cancelled`): the stream then ends on its own and
the test finishes in about a second instead of paying the 5 s grace-then-kill window.

WHAT IS ASSERTED is the exact shape of the pair: `time_limit` exactly once, and NO
`cancelled` at all. The count matters in both directions — a `cancelled` frame is the
defect, and a missing `time_limit` would mean the cap never fired, in which case
"no cancelled" proves nothing.
"""

import json
import time

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.domain.external_agent import AcpClient
from app.api.v1.external_agent_router import router as external_agent_router

app = FastAPI()
app.include_router(external_agent_router)


# A cooperative-but-slow agent: a chunk every 0.2 s until cancelled, then the prompt's
# own response (which is what ends `stream_prompt`). stdout writes are locked because
# the turn streams from a thread while the reader keeps consuming stdin.
SLOW_STREAMER = r"""
import json, sys, threading, time

_lock = threading.Lock()
_cancel = threading.Event()


def send(obj):
    with _lock:
        sys.stdout.write(json.dumps(obj) + "\n")
        sys.stdout.flush()


def stream_turn(pid):
    for i in range(300):
        if _cancel.is_set():
            break
        send({"jsonrpc": "2.0", "method": "session/update", "params": {
            "sessionId": "slow-1",
            "update": {"content": {"type": "text", "text": f"chunk{i} "},
                       "sessionUpdate": "agent_message_chunk"},
        }})
        time.sleep(0.2)
    send({"jsonrpc": "2.0", "id": pid,
          "result": {"stopReason": "cancelled" if _cancel.is_set() else "end_turn"}})


for line in sys.stdin:
    try:
        msg = json.loads(line)
    except Exception:
        continue
    method = msg.get("method")
    if method == "initialize":
        send({"jsonrpc": "2.0", "id": msg["id"], "result": {}})
    elif method == "session/new":
        send({"jsonrpc": "2.0", "id": msg["id"], "result": {"sessionId": "slow-1"}})
        send({"jsonrpc": "2.0", "method": "session/update", "params": {
            "sessionId": "slow-1",
            "update": {"size": 100, "used": 1, "sessionUpdate": "usage_update"},
        }})
    elif method == "session/set_config_option":
        send({"jsonrpc": "2.0", "id": msg["id"], "result": {"configOptions": []}})
    elif method == "session/cancel":
        _cancel.set()
    elif method == "session/prompt":
        threading.Thread(target=stream_turn, args=(msg["id"],), daemon=True).start()
    elif "id" in msg:
        # session/close and anything else a client may ask: answer so close() is quick
        send({"jsonrpc": "2.0", "id": msg["id"], "result": {}})
"""


def _patch(monkeypatch, client, max_turn_seconds: int):
    """The router's runtime-imported client, an ENABLED Exa, and a 1 s whole-turn cap."""
    import app.api.v1.external_agent_router as rtr
    import app.domain.external_agent as domain

    monkeypatch.setattr(rtr, "get_acp_client", lambda *a, **k: client)
    monkeypatch.setattr(domain, "get_acp_client", lambda *a, **k: client)

    async def _fake_get_config(_db):
        return domain.ExternalAgentConfig(enabled=True, max_turn_seconds=max_turn_seconds)

    async def _fake_db():
        yield None

    monkeypatch.setattr(rtr, "get_config", _fake_get_config)
    monkeypatch.setattr(rtr, "_db", _fake_db)

    # The credential guard reads the REAL isolated home; this test is about the stream's
    # stop bookkeeping, and the guard's own facts are pinned elsewhere.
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


def _next_status(ws, timeout=12.0):
    end = time.time() + timeout
    while time.time() < end:
        ev = ws.receive_json()
        if ev.get("type") == "status":
            return ev["status"]
    raise AssertionError("no status within timeout")


def test_a_time_limited_turn_reports_time_limit_and_never_cancelled(monkeypatch, tmp_path):
    script = tmp_path / "slow_acp.py"
    script.write_text(SLOW_STREAMER, encoding="utf-8")

    client = AcpClient(command=["python3", str(script)], cwd=str(tmp_path))
    _patch(monkeypatch, client, max_turn_seconds=1)

    with TestClient(app) as tc:
        with tc.websocket_connect("/external-agent/ws") as ws:
            assert _next_status(ws) == "connecting"
            assert _next_status(ws) == "ready"

            ws.send_json({"type": "prompt", "text": "go"})

            statuses: list[str] = []
            kinds: list[str] = []
            deadline = time.time() + 20
            while time.time() < deadline:
                ev = ws.receive_json()
                kinds.append(ev.get("type"))
                if ev.get("type") == "status":
                    statuses.append(ev.get("status"))
                if ev.get("type") == "done":
                    break

            assert "done" in kinds, f"the turn never ended: statuses={statuses}"
            # THE PIN: the reason appears, and the halt's own note does not follow it.
            assert statuses.count("time_limit") == 1, statuses
            assert "cancelled" not in statuses, statuses
            # an error frame would mean the halt path died rather than reported
            assert "error" not in statuses, statuses
