"""The DuckDuckGo tool's region guard and its one-engine retry (2026-12-17, the clean-room matrix).

Measured on `express-3` and on the host: the tool passed the schema default region `wt-wt` straight
to `ddgs`; ddgs engines parse a region as `<country>-<lang>`, so the Wikipedia engine dialled
`wt.wikipedia.org` — no DNS record — and whenever the other engines returned nothing the whole
search failed with `DNSError` instead of `No results found`.

Two rules are pinned here:

1. A region `ddgs` cannot parse (`wt-wt`, malformed, empty) becomes the library's own default
   `us-en` — and the schema advertises that default, never the retired spelling.
2. One engine's failure cannot fail the whole search: ddgs's `auto` backend runs the head engines
   first and re-raises the last engine's error when none answered, so the tool retries once with
   those engines excluded.
"""

from __future__ import annotations

import pytest

from app.domain.tools.builtin.duckduckgo_handler import (
    DEFAULT_REGION,
    HEAD_ENGINES,
    DuckDuckGoTool,
    normalize_region,
)


class _FakeDDGS:
    """Records every `text()` call; raises/returns per the scripted outcomes."""

    calls: list[dict] = []
    outcomes: list = []

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def text(self, query, **kwargs):
        type(self).calls.append({"query": query, **kwargs})
        outcome = type(self).outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


@pytest.fixture
def fake_ddgs(monkeypatch: pytest.MonkeyPatch) -> type[_FakeDDGS]:
    _FakeDDGS.calls = []
    _FakeDDGS.outcomes = []
    monkeypatch.setattr("ddgs.DDGS", _FakeDDGS)
    return _FakeDDGS


_ONE_RESULT = [{"title": "T", "href": "https://example.invalid/t", "body": "snippet"}]


class TestTheRegion:
    def test_the_retired_spelling_becomes_the_library_default(self):
        assert normalize_region("wt-wt") == DEFAULT_REGION == "us-en"
        assert normalize_region(" WT-WT ") == "us-en"

    def test_a_real_region_is_kept_case_folded(self):
        assert normalize_region("us-en") == "us-en"
        assert normalize_region("UK-EN") == "uk-en"
        assert normalize_region("de-de") == "de-de"

    def test_anything_unparseable_becomes_the_default(self):
        assert normalize_region("") == "us-en"
        assert normalize_region(None) == "us-en"
        assert normalize_region("germany") == "us-en"
        assert normalize_region("en-us-extra") == "us-en"

    def test_the_schema_advertises_a_region_ddgs_can_parse(self):
        tool = DuckDuckGoTool()
        assert tool.config_schema["properties"]["region"]["default"] == "us-en"
        assert tool.arguments_schema["properties"]["region"]["default"] == "us-en"
        assert "wt-wt" not in str(tool.config_schema)
        assert "wt-wt" not in str(tool.arguments_schema)


class TestTheSearch:
    @pytest.mark.anyio
    async def test_a_stored_wt_region_never_reaches_ddgs(
        self, fake_ddgs: type[_FakeDDGS]
    ) -> None:
        fake_ddgs.outcomes = [_ONE_RESULT]

        result = await DuckDuckGoTool().execute({"region": "wt-wt"}, query="python")

        assert result["success"] is True
        assert result["results_count"] == 1
        assert fake_ddgs.calls[0]["region"] == "us-en"

    @pytest.mark.anyio
    async def test_an_engine_failure_retries_without_the_head_engines(
        self, fake_ddgs: type[_FakeDDGS]
    ) -> None:
        """The `wt.wikipedia.org` DNSError class: one dead engine must not fail the search."""
        fake_ddgs.outcomes = [RuntimeError("DNSError: wt.wikipedia.org"), _ONE_RESULT]

        result = await DuckDuckGoTool().execute({}, query="python")

        assert result["success"] is True
        assert result["results_count"] == 1
        assert len(fake_ddgs.calls) == 2
        assert "backend" not in fake_ddgs.calls[0]
        backend = fake_ddgs.calls[1]["backend"]
        for engine in HEAD_ENGINES:
            assert engine not in backend.split(","), backend
        assert "duckduckgo" in backend.split(","), backend

    @pytest.mark.anyio
    async def test_the_first_error_stands_when_the_retry_fails_too(
        self, fake_ddgs: type[_FakeDDGS]
    ) -> None:
        fake_ddgs.outcomes = [RuntimeError("DNSError: first"), RuntimeError("second")]

        result = await DuckDuckGoTool().execute({}, query="python")

        assert result["success"] is False
        assert "DNSError: first" in result["error"]
