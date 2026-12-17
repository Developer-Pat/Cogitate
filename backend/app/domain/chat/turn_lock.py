"""THE PER-SESSION TURN LOCK — one turn at a time in a session on `/chat/stream`.

Measured on a live install (2026-12-17): a send accepted while a turn was still streaming ran a
SECOND turn beside the first — the two interleaved their messages (`user, user, assistant,
assistant`). The streaming endpoint had no per-session guard at all: the composer's flag was the
only thing standing in the way, and that flag is React state fed AFTER an await (and mirrored
every 100 ms from the service), so a send pressed before it rendered slipped through; a second
tab or an external caller has no flag at all. (`/agent-chat/message` has carried its own
per-session lock since 2026-08-30 — this is the streaming surface's.)

THE RULE: a turn holds its session's token for the whole stream — from before the context is
built until the generator's `finally` runs (completion, error, or the client closing the stream).
A second send finds the token held and is REFUSED with the `event: error` frame
(`turn_in_progress`) — the same frame every other pre-turn refusal rides, so the frontend needs
no new path.

Why a dict and not `asyncio.Lock`: a lock would QUEUE the second turn, and a user who pressed
send again wants to be told the first turn is still running — not to have a second reply start
minutes later. The check-and-set has no await inside it, so it is atomic on the event loop; the
app is one process over one SQLite file.
"""

from __future__ import annotations

# session_id -> the token of the turn that holds it.
_active_turns: dict[int, str] = {}


def try_acquire(session_id: int, token: str) -> bool:
    """Claim the session's turn slot, or ``False`` when a turn already holds it."""
    if session_id in _active_turns:
        return False
    _active_turns[session_id] = token
    return True


def release(session_id: int, token: str) -> None:
    """Release the slot THIS turn holds. Idempotent; never frees another turn's token."""
    if _active_turns.get(session_id) == token:
        del _active_turns[session_id]


def is_active(session_id: int) -> bool:
    """Whether a turn is in flight for the session (the status read)."""
    return session_id in _active_turns


def active_session_ids() -> tuple[int, ...]:
    """Every session with a turn in flight (diagnostics)."""
    return tuple(_active_turns)
