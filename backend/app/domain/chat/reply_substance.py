"""WHEN A REPLY CARRIES NO VISIBLE ANSWER — the one test, for the stream wrapper and the guards.

Measured on a live install (2026-12-17, session 253, `inclusionai/ling-3.0-flash` via OpenRouter):
the turn's final call returned *"Let me pull in a few more…"* followed by **4,656 newline
characters** (4,779 chars, 123 non-whitespace, no tool calls, `finish_reason=stop`). Every guard
asked `bool(accumulated_content)` or `.strip()` — and the preamble passed both, so the blanks were
saved and rendered as the answer ("says a line and dies").

THE RULE: a reply is an ANSWER when at least one non-whitespace character is present AND the
visible text is not swamped by whitespace. On a long body (> 200 chars) whitespace beyond 95 % is
not formatting — no real answer (prose, markdown, code) is 95 % blanks — it is degeneration. A
SHORT reply is valid whatever its length: "Blue." is an answer, and the ratio rule only speaks on
a long body.

One home because three readers must agree: the stream wrapper (`_stream_llm_response` flags it as
an empty completion so the loop retries once and, if that fails, the turn says why), the loop's
end-of-turn and nothing-to-show checks, and the empty-message guard in `finalize_response`.
"""

from __future__ import annotations

import re

# One non-whitespace character per this many characters (=> > 95% whitespace) on a LONG body is
# degeneration, not formatting.
WHITESPACE_RATIO = 20
# The ratio rule only speaks past this length: a short reply cannot be "mostly blanks".
SHORT_REPLY_CHARS = 200

_WHITESPACE = re.compile(r"\s+")


def visible_chars(text: str | None) -> int:
    """How many characters of `text` a reader actually sees (whitespace removed)."""
    return len(_WHITESPACE.sub("", text or ""))


def has_visible_answer(text: str | None) -> bool:
    """Whether `text` is an ANSWER a reader can see — not blanks with a caption."""
    raw = text or ""
    squeezed = visible_chars(raw)
    if squeezed == 0:
        return False
    if len(raw) > SHORT_REPLY_CHARS and squeezed * WHITESPACE_RATIO < len(raw):
        return False
    return True
