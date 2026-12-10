"""The local-discovery read — what answers on THIS machine, whether or not a row names it.

`GET /providers/local/occupancy` answers over the provider ROWS, so a fresh install (0 rows)
learns nothing from it. Discovery answers the first-run question instead: dial the local
defaults, report what answered and what it could run, and name any row already pointing there.
The probes are monkeypatched — no real daemons in the unit tests.
"""

import pytest

from app.domain.providers import availability
from app.domain.providers import local_occupancy_service as svc
from app.domain.providers.provider_endpoints import canonical_endpoint

OLLAMA_URL = canonical_endpoint("ollama") or ""


def _candidate(provider_type: str) -> dict:
    """One default candidate, by type — so the test never keeps a second copy of an address."""
    return next(c for c in svc.local_candidates() if c["provider_type"] == provider_type)


class FakeClient:
    """A fake httpx.AsyncClient answering by FULL url — an unlisted url fails loudly."""

    def __init__(self, answers):
        self._answers = answers

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def get(self, url):
        for full_url, payload in self._answers.items():
            if url == full_url:
                if payload is None:
                    raise Exception("connection refused")
                return _FakeResponse(payload)
        raise Exception(f"no answer for {url}")

    async def __call__(self, *a, **k):
        return self


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


def _install(monkeypatch, answers):
    monkeypatch.setattr(availability.httpx, "AsyncClient", lambda **kw: FakeClient(answers))


def test_the_default_candidates_are_the_two_local_daemons():
    """ollama (from the registry) and llama.cpp (the server's own published address)."""
    types = [c["provider_type"] for c in svc.local_candidates()]
    assert types == ["ollama", "llama"]
    assert _candidate("ollama")["base_url"] == OLLAMA_URL
    assert _candidate("llama")["base_url"] == "http://127.0.0.1:8080/v1"
    assert all(c["source"] == "default" for c in svc.local_candidates())


@pytest.mark.asyncio
async def test_a_rowless_machine_reports_the_server_that_answers(monkeypatch):
    """The defect this read exists for: zero rows, and ollama is running."""
    _install(monkeypatch, {
        f"{OLLAMA_URL}/api/tags": {"models": [{"name": "phi4-mini:latest"}]},
        "http://127.0.0.1:8080/v1/models": None,
    })
    result = await svc.discover_local(svc.local_candidates(), [])

    ollama = next(c for c in result["candidates"] if c["provider_type"] == "ollama")
    llama = next(c for c in result["candidates"] if c["provider_type"] == "llama")
    assert ollama["state"] == "healthy"
    assert ollama["models"] == ["phi4-mini:latest"]
    assert ollama["configured_as"] is None
    assert llama["state"] == "down"
    assert llama["models"] == []
    assert result["running"] == ["ollama"]


@pytest.mark.asyncio
async def test_nothing_answers_on_a_bare_machine(monkeypatch):
    _install(monkeypatch, {
        f"{OLLAMA_URL}/api/tags": None,
        "http://127.0.0.1:8080/v1/models": None,
    })
    result = await svc.discover_local(svc.local_candidates(), [])

    assert [c["state"] for c in result["candidates"]] == ["down", "down"]
    assert result["running"] == []


@pytest.mark.asyncio
async def test_ollama_running_with_no_model_pulled_is_healthy_and_empty(monkeypatch):
    """Reachable but nothing to adopt — a state the tab must say out loud."""
    _install(monkeypatch, {
        f"{OLLAMA_URL}/api/tags": {"models": []},
        "http://127.0.0.1:8080/v1/models": None,
    })
    result = await svc.discover_local(svc.local_candidates(), [])

    ollama = next(c for c in result["candidates"] if c["provider_type"] == "ollama")
    assert ollama["state"] == "healthy"
    assert ollama["models"] == []


@pytest.mark.asyncio
async def test_llama_serving_one_model(monkeypatch):
    """The reverse case, and the openai-compatible listing is what is adoptable."""
    _install(monkeypatch, {
        f"{OLLAMA_URL}/api/tags": None,
        "http://127.0.0.1:8080/v1/models": {"data": [{"id": "bonsai-8b"}]},
    })
    result = await svc.discover_local(svc.local_candidates(), [])

    llama = next(c for c in result["candidates"] if c["provider_type"] == "llama")
    assert llama["state"] == "healthy"
    assert llama["models"] == ["bonsai-8b"]
    assert result["running"] == ["llama"]


@pytest.mark.asyncio
async def test_an_existing_row_is_named_rather_than_offered_twice(monkeypatch):
    """A row already at this address means the answer is 'configured', not another adopt."""
    _install(monkeypatch, {
        f"{OLLAMA_URL}/api/tags": {"models": [{"name": "phi4-mini"}]},
        "http://127.0.0.1:8080/v1/models": None,
    })
    rows = [{"name": "ollama", "provider_type": "ollama", "base_url": f"{OLLAMA_URL}/"}]
    result = await svc.discover_local(svc.local_candidates(), rows)

    ollama = next(c for c in result["candidates"] if c["provider_type"] == "ollama")
    assert ollama["configured_as"] == "ollama"


@pytest.mark.asyncio
async def test_a_typed_address_is_probed_beside_the_defaults(monkeypatch):
    """The LAN half: an address on another box, dialled once, marked as the caller's."""
    typed = {"provider_type": "llama", "base_url": "http://192.168.0.10:8080/v1", "source": "typed"}
    _install(monkeypatch, {
        f"{OLLAMA_URL}/api/tags": None,
        "http://127.0.0.1:8080/v1/models": None,
        "http://192.168.0.10:8080/v1/models": {"data": [{"id": "qwen3-14b"}]},
    })
    result = await svc.discover_local([*svc.local_candidates(), typed], [])

    found = next(c for c in result["candidates"] if c["source"] == "typed")
    assert found["base_url"] == "http://192.168.0.10:8080/v1"
    assert found["state"] == "healthy"
    assert found["models"] == ["qwen3-14b"]
    assert result["running"] == ["llama"]


@pytest.mark.asyncio
async def test_catalogue_is_not_what_is_resident(monkeypatch):
    """Adoption needs the PULLED set; the availability read needs the loaded one.

    ollama loads on demand, so a pulled-but-cold model is adoptable even though /api/ps is empty.
    One daemon, two questions — and swapping them is how the tab would offer nothing on a box
    that can answer.
    """
    _install(monkeypatch, {
        f"{OLLAMA_URL}/api/tags": {"models": [{"name": "phi4-mini:latest"}]},
        f"{OLLAMA_URL}/api/ps": {"models": [{"model": "other:7b"}]},
    })
    provider = {"provider_type": "ollama", "base_url": OLLAMA_URL}

    assert await availability.catalogue_models(provider) == ["phi4-mini:latest"]
    assert await availability.served_models(provider) == ["other:7b"]
