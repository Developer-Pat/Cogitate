"""The install's model match — the first offer that meets an agent's declared model need.

What these defend:

- the offers are walked in `sort_order`, the first dialable one that is not failed by a fact
  wins — the answer carries the offers with their verdicts, so "why not the top pick" is
  readable;
- a fact that FAILS the need excludes an offer (tool calling false, a smaller context window, a
  thinking level over the ceiling);
- a MISSING fact never fails an offer — the facts are provider claims or stored defaults, and
  the POST is the arbiter. Measured 2026-12-25: `deepseek-flash` cached `function_calling: false`
  because `DEEPSEEK_MODEL_METADATA` was keyed `deepseek-v4-flash` — the top pick read as unable
  to call tools;
- a `local` offer names a server and no model, so it is skipped;
- no offer at all is a REASON, never a guess.
"""

import pytest
from sqlalchemy import delete

from app.domain.agents.package_format import ModelRequirement
from app.domain.providers import readiness
from app.domain.providers.agent_model_match import match_agent_model, service_override
from app.infrastructure.database.models import (
    CuratedModel,
    Provider,
    ProviderModelCache,
    SetupPick,
)


async def _bare(db) -> None:
    for model in (SetupPick, ProviderModelCache, CuratedModel, Provider):
        await db.execute(delete(model))
    await db.commit()


@pytest.fixture
def keyed(monkeypatch):
    """`deepseek` and `openrouter` hold a key; no settings/env fallback interferes."""
    keys = {"deepseek": "sk-test", "openrouter": "sk-test"}
    monkeypatch.setattr(readiness.env_key_store, "get_key", lambda kind: keys.get(kind))
    monkeypatch.setattr(readiness, "_settings_key", lambda kind: "")
    return keys


def _provider(name="deepseek", provider_type="deepseek", base_url="https://api.deepseek.com"):
    return Provider(
        name=name,
        display_name=name,
        provider_type=provider_type,
        base_url=base_url,
        is_active=True,
        config={},
    )


def _pick(
    key,
    *,
    provider_name="deepseek",
    model_id="deepseek-flash",
    sort_order=10,
    tier="strong",
    needs_kind="key",
    needs_env="DEEPSEEK_API_KEY",
):
    return SetupPick(
        key=key,
        label=key,
        provider_name=provider_name,
        provider_type=provider_name,
        model_id=model_id,
        tier=tier,
        needs_kind=needs_kind,
        needs_env=needs_env,
        sort_order=sort_order,
        is_active=True,
    )


def _cache(provider_id, model_id, *, function_calling=False, context_length=None, raw_data=None):
    return ProviderModelCache(
        provider_id=provider_id,
        model_id=model_id,
        name=model_id,
        function_calling=function_calling,
        context_length=context_length,
        raw_data=raw_data,
    )


async def _two_offers(db):
    """deepseek (sort 10) before openrouter (sort 20), plus a local llama offer (sort 70)."""
    deepseek = _provider("deepseek")
    openrouter = _provider("openrouter", "openrouter", "https://openrouter.ai/api/v1")
    db.add_all([deepseek, openrouter])
    await db.flush()
    db.add_all(
        [
            _pick("deepseek-flash", provider_name="deepseek", sort_order=10),
            _pick(
                "openrouter-deepseek",
                provider_name="openrouter",
                model_id="deepseek/deepseek-v4-flash",
                sort_order=20,
            ),
            _pick(
                "llama-local",
                provider_name="llama",
                model_id=None,
                sort_order=70,
                tier="grab bag",
                needs_kind="local",
                needs_env=None,
            ),
        ]
    )
    await db.commit()
    return deepseek, openrouter


async def test_the_first_offer_that_meets_the_need_is_chosen(test_session, keyed):
    await _bare(test_session)
    deepseek, openrouter = await _two_offers(test_session)
    test_session.add_all(
        [
            _cache(deepseek.id, "deepseek-flash", function_calling=True),
            _cache(openrouter.id, "deepseek/deepseek-v4-flash", function_calling=True),
        ]
    )
    await test_session.commit()

    match = await match_agent_model(test_session, ModelRequirement(tools=True))

    assert match.service == ("deepseek", "deepseek-flash")
    assert match.offers[0].key == "deepseek-flash"
    assert match.offers[0].chosen is True
    assert match.alternatives == (("openrouter", "deepseek/deepseek-v4-flash"),), (
        "a later offer that also qualifies is an alternative, not a second choice"
    )
    assert match.offers[1].chosen is False and match.offers[1].reason == ""
    assert match.offers[2].key == "llama-local" and "no provider row" in match.offers[2].reason


async def test_a_fact_that_fails_the_need_excludes_the_offer(test_session, keyed):
    await _bare(test_session)
    deepseek, openrouter = await _two_offers(test_session)
    test_session.add_all(
        [
            _cache(deepseek.id, "deepseek-flash", function_calling=False),
            _cache(openrouter.id, "deepseek/deepseek-v4-flash", function_calling=True),
        ]
    )
    await test_session.commit()

    match = await match_agent_model(test_session, ModelRequirement(tools=True))

    assert match.service == ("openrouter", "deepseek/deepseek-v4-flash")
    assert match.offers[0].chosen is False
    assert "tool calling" in match.offers[0].reason


async def test_a_tool_fact_reads_the_payload_before_the_column(test_session, keyed):
    """An older-build cache row says false for every model — the payload's `tools` decides."""
    await _bare(test_session)
    deepseek, _ = await _two_offers(test_session)
    test_session.add(
        _cache(
            deepseek.id,
            "deepseek-flash",
            function_calling=False,
            raw_data={"supported_parameters": ["tools", "temperature"]},
        )
    )
    await test_session.commit()

    match = await match_agent_model(test_session, ModelRequirement(tools=True))

    assert match.service == ("deepseek", "deepseek-flash")


async def test_a_missing_fact_never_fails_the_offer(test_session, keyed):
    await _bare(test_session)
    await _two_offers(test_session)  # no cache row at all for either model

    match = await match_agent_model(test_session, ModelRequirement(tools=True))

    assert match.service == ("deepseek", "deepseek-flash")


async def test_an_inactive_provider_row_is_skipped(test_session, keyed):
    await _bare(test_session)
    deepseek, _ = await _two_offers(test_session)
    deepseek.is_active = False
    await test_session.commit()

    match = await match_agent_model(test_session, ModelRequirement(tools=True))

    assert match.offers[0].chosen is False
    assert "inactive" in match.offers[0].reason
    assert match.service == ("openrouter", "deepseek/deepseek-v4-flash")


async def test_an_undialable_offer_is_skipped(test_session, monkeypatch):
    await _bare(test_session)
    keys = {"openrouter": "sk-test"}  # deepseek holds no key

    monkeypatch.setattr(readiness.env_key_store, "get_key", lambda kind: keys.get(kind))
    monkeypatch.setattr(readiness, "_settings_key", lambda kind: "")

    await _two_offers(test_session)

    match = await match_agent_model(test_session, ModelRequirement(tools=True))

    assert match.service == ("openrouter", "deepseek/deepseek-v4-flash")
    assert match.offers[0].chosen is False
    assert "no key" in match.offers[0].reason


async def test_a_local_offer_names_a_server_not_a_model(test_session, keyed):
    await _bare(test_session)
    llama = _provider("llama", "llama", "http://127.0.0.1:8080/v1")
    test_session.add(llama)
    await test_session.flush()
    test_session.add(
        _pick(
            "llama-local",
            provider_name="llama",
            model_id=None,
            sort_order=70,
            tier="grab bag",
            needs_kind="local",
            needs_env=None,
        )
    )
    await test_session.commit()

    match = await match_agent_model(test_session, ModelRequirement(tools=True))

    assert match.service is None
    assert match.offers[0].chosen is False
    assert "Local LLM tab" in match.offers[0].reason
    assert "no offer meets" in match.reason


async def _local_install(db, *, model: str = "LFM2.5-2.6B-Q4_K_M"):
    """A local-model install: the llama row IS the default (its config names the model) + the
    local offer pick (which names no model)."""
    llama = _provider(
        "llama-host-docker-internal", "llama", "http://host.docker.internal:8080/v1"
    )
    llama.is_default = True
    llama.config = {"default_model": model}
    db.add(llama)
    await db.flush()
    db.add(
        _pick(
            "llama-local",
            provider_name="llama",
            model_id=None,
            sort_order=70,
            tier="grab bag",
            needs_kind="local",
            needs_env=None,
        )
    )
    await db.commit()
    return llama


async def test_the_installs_own_chat_model_can_meet_the_need_when_no_offer_does(
    test_session, keyed
):
    """A local-model install: the offer names no model, the model the install runs is a candidate.

    Measured 2026-12-31 (the desk image's first boot): provision.sh waited for a chat model, a
    local model resolved, and every reporter package was refused — "no model meets the package's
    model need" — because the offers walk skips a `local` offer. The model the install actually
    answers chat with (the adopted model on its provider row) is a candidate under the same facts.
    """
    await _bare(test_session)
    await _local_install(test_session)

    match = await match_agent_model(
        test_session, ModelRequirement(tools=True, context=32_000, thinking="none")
    )

    assert match.service == ("llama-host-docker-internal", "LFM2.5-2.6B-Q4_K_M")
    assert match.offers[0].key == "llama-local" and match.offers[0].chosen is False
    assert match.offers[-1].chosen is True
    assert match.offers[-1].provider == "llama-host-docker-internal"


async def test_the_installs_chat_model_is_excluded_by_a_failing_fact(test_session, keyed):
    await _bare(test_session)
    llama = await _local_install(test_session)
    test_session.add(_cache(llama.id, "LFM2.5-2.6B-Q4_K_M", function_calling=False))
    await test_session.commit()

    match = await match_agent_model(test_session, ModelRequirement(tools=True))

    assert match.service is None
    assert "tool calling" in match.reason
    assert "no offer meets the requirement" in match.reason


async def test_an_offer_still_outranks_the_installs_chat_model(test_session, keyed):
    await _bare(test_session)
    deepseek = _provider("deepseek")
    test_session.add(deepseek)
    await test_session.flush()
    test_session.add(_pick("deepseek-flash", provider_name="deepseek", sort_order=10))
    await _local_install(test_session)

    match = await match_agent_model(test_session, ModelRequirement(tools=True))

    assert match.service == ("deepseek", "deepseek-flash")
    assert match.offers[0].chosen is True


async def test_a_small_context_window_fails_the_need(test_session, keyed):
    await _bare(test_session)
    deepseek, _ = await _two_offers(test_session)
    test_session.add(_cache(deepseek.id, "deepseek-flash", context_length=8_000))
    await test_session.commit()

    match = await match_agent_model(
        test_session, ModelRequirement(tools=False, context=32_000)
    )

    assert match.offers[0].chosen is False
    assert "context window 8000" in match.offers[0].reason
    assert match.service == ("openrouter", "deepseek/deepseek-v4-flash"), (
        "the walk continues past a failed offer — a missing fact on the next one stands"
    )


async def test_a_thinking_ceiling_excludes_a_model_that_thinks(test_session, keyed):
    await _bare(test_session)
    deepseek, _ = await _two_offers(test_session)
    test_session.add(
        CuratedModel(
            provider_id=deepseek.id,
            model_id="deepseek-flash",
            model_name="DeepSeek Flash",
            thinking="medium",
            is_active=True,
        )
    )
    await test_session.commit()

    match = await match_agent_model(
        test_session, ModelRequirement(tools=False, thinking="none")
    )

    assert match.offers[0].chosen is False
    assert "thinking" in match.offers[0].reason
    assert match.service == ("openrouter", "deepseek/deepseek-v4-flash")


async def test_no_offers_at_all_is_a_reason_not_a_guess(test_session, keyed):
    await _bare(test_session)

    match = await match_agent_model(test_session, ModelRequirement(tools=True))

    assert match.service is None
    assert match.offers == ()
    assert "no setup offers" in match.reason


async def test_an_override_needs_both_flags(test_session, keyed):
    await _bare(test_session)
    await _two_offers(test_session)

    service, reason = await service_override(test_session, "deepseek", None)

    assert service is None
    assert "required together" in reason


async def test_an_override_names_a_provider_row_that_exists(test_session, keyed):
    await _bare(test_session)
    await _two_offers(test_session)

    service, reason = await service_override(test_session, "nope", "x")

    assert service is None
    assert "no provider row" in reason


async def test_an_override_needs_a_registered_model(test_session, keyed):
    await _bare(test_session)
    deepseek, _ = await _two_offers(test_session)
    test_session.add(_cache(deepseek.id, "deepseek-flash", function_calling=True))
    await test_session.commit()

    service, reason = await service_override(test_session, "deepseek", "deepseek-typo")
    assert service is None
    assert "not in deepseek's registered list" in reason

    service, reason = await service_override(test_session, "deepseek", "deepseek-flash")
    assert service == ("deepseek", "deepseek-flash")
    assert reason == ""


async def test_an_override_with_no_registered_models_says_to_sync(test_session, keyed):
    await _bare(test_session)
    await _two_offers(test_session)

    service, reason = await service_override(test_session, "deepseek", "deepseek-flash")

    assert service is None
    assert "no registered models" in reason


async def test_an_override_compares_a_gguf_path_by_its_stem(test_session, keyed):
    await _bare(test_session)
    llama = _provider("llama", "llama", "http://127.0.0.1:8080/v1")
    test_session.add(llama)
    await test_session.flush()
    test_session.add(_cache(llama.id, "/models/Bonsai-27B-Q1_0.gguf"))
    await test_session.commit()

    service, reason = await service_override(test_session, "llama", "Bonsai-27B-Q1_0")

    assert service == ("llama", "Bonsai-27B-Q1_0")
    assert reason == ""


def test_the_deepseek_metadata_knows_the_live_flash_id():
    """The live `/models` id is `deepseek-flash`; the metadata must answer for it."""
    from app.domain.providers.deepseek_client import DEEPSEEK_MODEL_METADATA

    assert "deepseek-flash" in DEEPSEEK_MODEL_METADATA
    assert DEEPSEEK_MODEL_METADATA["deepseek-flash"]["function_calling"] is True
    assert DEEPSEEK_MODEL_METADATA["deepseek-flash"] is DEEPSEEK_MODEL_METADATA[
        "deepseek-v4-flash"
    ], "one block for the two ids, never a copy to drift"
