"""The MODEL verdict — is the agent's configured model one this service will serve?

The second level of the availability ladder. The availability read (test_availability.py) answers
"is this service up, and what does it list"; this compares an agent's configured `model` against
that listing. What these tests pin:

* a cloud row: the configured id is IN the catalogue it reported → present; absent → not_listed
  (blocking);
* the vendor prefix is NOT a filename — a basename match must not pass for a cloud id (only a
  local openai-compatible server lists paths);
* **ollama's listing for membership is `/api/tags` (the pulled catalogue), never `/api/ps`** — the
  availability payload carries the LOADED models, and ollama loads on demand, so a pulled-but-idle
  model would read as missing; a bare name matches the implicit `:latest` tag;
* **llama.cpp's single-model echo**: a local openai-compatible server serves what it loaded and may
  answer for an id its listing does not carry — absence is UNVERIFIED, never a block;
* a service that did not answer (down / unconfigured / unknown) cannot be checked → unverified,
  and the reason carries the service's own reason;
* a provider that answered with an empty listing has nothing to compare → unverified.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import pytest

from app.domain.providers import availability as av

LOCAL_OLLAMA = {
    "id": 1, "name": "ollama", "provider_type": "ollama",
    "base_url": "http://localhost:11434",
}
LOCAL_LLAMA = {
    "id": 6, "name": "llama", "provider_type": "openai",
    "base_url": "http://127.0.0.1:8080/v1",
}
CLOUD_DEEPSEEK = {
    "id": 3, "name": "deepseek", "provider_type": "deepseek",
    "base_url": "https://api.deepseek.com",
}


@pytest.fixture(autouse=True)
def _cold_cache():
    av.clear_cache()
    av.clear_observations()
    av.clear_facts()
    yield
    av.clear_cache()
    av.clear_observations()
    av.clear_facts()


def _probe_from(answers: Dict[Tuple[str, str], Optional[Dict[str, Any]]], calls: Optional[list] = None):
    async def probe(base_url: str, path: str, headers=None):
        if calls is not None:
            calls.append((base_url, path))
        return answers.get((base_url, path))

    return probe


def _reading(
    *,
    state: str = av.STATE_AVAILABLE,
    models: Tuple[str, ...] = (),
    reason: str = "the provider answers",
) -> av.Availability:
    return av.Availability(
        provider_id=1,
        name="any",
        state=state,
        reason=reason,
        checked_at="2026-12-20T00:00:00Z",
        models_served=models,
    )


# ── cloud: catalogue membership is exact ─────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_cloud_model_in_the_catalogue_is_present() -> None:
    reading = _reading(models=("deepseek/deepseek-v4-flash", "deepseek/deepseek-v4-pro"))

    verdict = await av.model_verdict(CLOUD_DEEPSEEK, reading, "deepseek/deepseek-v4-flash")

    assert verdict.state == av.MODEL_PRESENT
    assert verdict.usable is True
    assert "deepseek/deepseek-v4-flash" in verdict.reason


@pytest.mark.anyio
async def test_cloud_model_absent_from_the_catalogue_is_not_listed() -> None:
    reading = _reading(models=("deepseek/deepseek-v4-flash",))

    verdict = await av.model_verdict(CLOUD_DEEPSEEK, reading, "deepseek/some-retired-model")

    assert verdict.state == av.MODEL_NOT_LISTED
    assert verdict.usable is False
    assert "deepseek/some-retired-model" in verdict.reason


@pytest.mark.anyio
async def test_cloud_basename_match_does_not_pass_for_a_vendor_prefixed_id() -> None:
    """The vendor prefix is part of a cloud id — another vendor's same leaf must not match."""
    reading = _reading(models=("openrouter/deepseek-v4-flash",))

    verdict = await av.model_verdict(CLOUD_DEEPSEEK, reading, "deepseek/deepseek-v4-flash")

    assert verdict.state == av.MODEL_NOT_LISTED


@pytest.mark.anyio
async def test_cloud_reading_that_did_not_answer_is_unverified() -> None:
    reading = _reading(state=av.STATE_DOWN, reason="the connection was refused")

    verdict = await av.model_verdict(CLOUD_DEEPSEEK, reading, "deepseek/deepseek-v4-flash")

    assert verdict.state == av.MODEL_UNVERIFIED
    assert verdict.usable is None
    assert "the connection was refused" in verdict.reason


@pytest.mark.anyio
async def test_cloud_uncounted_reading_is_unverified_and_carries_the_reason() -> None:
    reading = av.Availability(
        provider_id=3, name="deepseek", state=av.STATE_UNKNOWN,
        reason="not checked — a page read does not call a cloud provider", checked_at="",
    )

    verdict = await av.model_verdict(CLOUD_DEEPSEEK, reading, "deepseek/deepseek-v4-flash")

    assert verdict.state == av.MODEL_UNVERIFIED
    assert verdict.usable is None
    assert "not checked" in verdict.reason


@pytest.mark.anyio
async def test_an_empty_listing_is_unverified_not_not_listed() -> None:
    reading = _reading(models=())

    verdict = await av.model_verdict(CLOUD_DEEPSEEK, reading, "deepseek/deepseek-v4-flash")

    assert verdict.state == av.MODEL_UNVERIFIED
    assert verdict.usable is None


# ── ollama: membership against /api/tags, never the loaded list ──────────────────────────────────

@pytest.mark.anyio
async def test_ollama_membership_reads_the_tags_catalogue_and_tolerates_latest(monkeypatch) -> None:
    calls: list = []
    monkeypatch.setattr(
        av, "probe_json",
        _probe_from(
            {("http://localhost:11434", "/api/tags"): {"models": [{"name": "phi4-mini:latest"}]}},
            calls,
        ),
    )
    # The availability payload holds /api/ps (loaded) — a pulled-but-idle model is NOT here.
    reading = _reading(models=("some-other:latest",))

    verdict = await av.model_verdict(LOCAL_OLLAMA, reading, "phi4-mini")

    assert verdict.state == av.MODEL_PRESENT
    assert verdict.usable is True
    assert calls == [("http://localhost:11434", "/api/tags")], "membership must read the catalogue"


@pytest.mark.anyio
async def test_ollama_model_absent_from_the_catalogue_is_not_listed(monkeypatch) -> None:
    monkeypatch.setattr(
        av, "probe_json",
        _probe_from(
            {("http://localhost:11434", "/api/tags"): {"models": [{"name": "phi4-mini:latest"}]}},
        ),
    )
    reading = _reading(models=())

    verdict = await av.model_verdict(LOCAL_OLLAMA, reading, "qwen3:8b")

    assert verdict.state == av.MODEL_NOT_LISTED
    assert verdict.usable is False


@pytest.mark.anyio
async def test_ollama_catalogue_that_answers_empty_is_unverified(monkeypatch) -> None:
    monkeypatch.setattr(av, "probe_json", _probe_from({}))
    reading = _reading(models=())

    verdict = await av.model_verdict(LOCAL_OLLAMA, reading, "phi4-mini")

    assert verdict.state == av.MODEL_UNVERIFIED
    assert verdict.usable is None


# ── llama.cpp local openai-compatible: absence is NOT proof of failure (the echo) ───────────────

@pytest.mark.anyio
async def test_local_openai_compat_matches_the_served_path_or_its_filename() -> None:
    reading = _reading(models=("/home/user/llama-models/Bonsai-27B-Q1_0.gguf",))

    by_path = await av.model_verdict(LOCAL_LLAMA, reading, "/home/user/llama-models/Bonsai-27B-Q1_0.gguf")
    by_name = await av.model_verdict(LOCAL_LLAMA, reading, "Bonsai-27B-Q1_0.gguf")

    assert by_path.state == av.MODEL_PRESENT
    assert by_name.state == av.MODEL_PRESENT


@pytest.mark.anyio
async def test_local_openai_compat_unlisted_id_is_unverified_not_blocked() -> None:
    """llama.cpp's single-model mode serves what it loaded and echoes it back — measured 2026-10-04."""
    reading = _reading(models=("/home/user/llama-models/Bonsai-27B-Q1_0.gguf",))

    verdict = await av.model_verdict(LOCAL_LLAMA, reading, "some-other-slug")

    assert verdict.state == av.MODEL_UNVERIFIED
    assert verdict.usable is None
    assert "echo" in verdict.reason.lower() or "still answer" in verdict.reason.lower()


# ── an agent that names no model ─────────────────────────────────────────────────────────────────

@pytest.mark.anyio
async def test_an_empty_model_names_nothing_to_check() -> None:
    reading = _reading(models=("deepseek/deepseek-v4-flash",))

    verdict = await av.model_verdict(CLOUD_DEEPSEEK, reading, "")

    assert verdict.state == av.MODEL_UNVERIFIED
    assert verdict.usable is None


# ── the stored string's route decoration is not part of the provider id ──────────────────────────

DEEPSEEK_ROW = {
    "id": 3, "name": "deepseek", "provider_type": "deepseek",
    "base_url": "https://api.deepseek.com",
}


@pytest.mark.anyio
async def test_a_tilde_escaped_deepseek_id_is_compared_as_the_provider_id() -> None:
    """`~deepseek/deepseek-v4-flash-latest` on a deepseek row is litellm's escape — the provider
    sees `deepseek-v4-flash-latest`; the catalogue never lists the decorated string."""
    listed = _reading(models=("deepseek-v4-flash-latest", "deepseek-v4-pro"))
    absent = _reading(models=("deepseek-flash", "deepseek-v4-pro"))

    present = await av.model_verdict(DEEPSEEK_ROW, listed, "~deepseek/deepseek-v4-flash-latest")
    missing = await av.model_verdict(DEEPSEEK_ROW, absent, "~deepseek/deepseek-v4-flash-latest")

    assert present.state == av.MODEL_PRESENT
    assert "deepseek-v4-flash-latest" in present.reason
    assert missing.state == av.MODEL_NOT_LISTED
    assert "the catalogue does not list deepseek-v4-flash-latest" in missing.reason
    assert "(declared as ~deepseek/deepseek-v4-flash-latest)" in missing.reason


@pytest.mark.anyio
async def test_the_rows_own_name_prefix_is_stripped_before_comparing() -> None:
    reading = _reading(models=("deepseek-flash",))

    verdict = await av.model_verdict(DEEPSEEK_ROW, reading, "deepseek/deepseek-flash")

    assert verdict.state == av.MODEL_PRESENT
    assert "deepseek-flash" in verdict.reason
