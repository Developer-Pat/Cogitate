"""The packaged express picks: what each may carry, and what a first-run install says about it.

Two rules live here.

1. **Every pick that is PRESSED names a model its OWN row can dial.** Measured on the first genuine
   install (2026-12-08): `openrouter-deepseek` carried `~deepseek/deepseek-v4-flash-latest` onto an
   `openrouter` row. A leading `~` is litellm's "call this provider directly" form
   (`litellm_route.litellm_model_string` honours it), so the pick asked for DeepSeek's own
   credentials — the very key the press had just *not* collected — and the first chat turn died with
   `LLM Provider NOT provided`. Readiness stayed green throughout, because it counts a provider that
   can be dialled, not a model that can answer.

2. **A `local` pick names a SERVER, not a model** (2026-12-09). What a local machine runs is
   whatever the box has loaded, so the model is chosen from the server's own listing on the Local
   LLM tab — which is where a local pick is adopted. The file must therefore carry no model for it,
   and every keyed pick must still carry one; both halves are pinned below.
"""

from app.domain.providers.express_setup import (
    describe_needs,
    packaged_picks,
    validate_pick,
)
from app.infrastructure.database.models import SetupPick


def _pick(**overrides) -> dict:
    """A minimal valid keyed pick, overridable."""
    pick = {
        "key": "zz-test",
        "label": "Test",
        "provider_name": "deepseek",
        "provider_type": "deepseek",
        "model_id": "deepseek-flash",
        "tier": "strong",
        "needs_kind": "key",
        "needs_env": "DEEPSEEK_API_KEY",
    }
    pick.update(overrides)
    return pick


def _local_row(**overrides) -> SetupPick:
    """An unsaved row is enough: `describe_needs` reads fields, never the session."""
    fields = {
        "key": "ollama-local",
        "label": "Ollama · on this machine",
        "provider_name": "ollama",
        "provider_type": "ollama",
        "model_id": None,
        "tier": "grab bag",
        "needs_kind": "local",
        "sort_order": 60,
    }
    fields.update(overrides)
    return SetupPick(**fields)


class TestPackagedPicks:
    def test_the_pack_is_valid(self) -> None:
        assert packaged_picks()

    def test_a_tilde_id_sits_only_on_its_own_provider_row(self) -> None:
        offenders = []
        for pick in packaged_picks():
            model_id = pick.get("model_id")
            if not model_id or not model_id.startswith("~"):
                continue
            named_provider = model_id[1:].split("/", 1)[0]
            if named_provider != pick["provider_type"]:
                offenders.append(
                    f"{pick['key']}: {model_id!r} on a {pick['provider_type']!r} row"
                )
        assert not offenders, (
            "a '~' id is litellm's call-this-provider-DIRECTLY form and needs that provider's "
            "own key:\n" + "\n".join(offenders)
        )

    def test_openrouter_picks_use_openrouter_slugs(self) -> None:
        """An OpenRouter row is dialled by slug; a display label or a local alias cannot resolve."""
        bad = [
            f"{p['key']}: {p['model_id']!r}"
            for p in packaged_picks()
            if p["provider_type"] == "openrouter"
            and (p["model_id"].startswith("~") or "/" not in p["model_id"])
        ]
        assert not bad, "openrouter picks must be `vendor/model` slugs:\n" + "\n".join(bad)

    def test_the_local_picks_name_a_server_and_no_model(self) -> None:
        """The first-run door: two local rows a stranger can press, both honest about the model."""
        local = [p for p in packaged_picks() if p["needs_kind"] == "local"]

        assert {p["key"] for p in local} == {"ollama-local", "llama-local"}
        assert {p["provider_type"] for p in local} == {"ollama", "llama"}
        for pick in local:
            assert pick["model_id"] is None, pick["key"]
            assert pick["tier"] == "grab bag", pick["key"]
            assert pick["verified_on"] is None, pick["key"]
            assert not pick.get("needs_env"), pick["key"]


class TestValidatePick:
    def test_a_keyed_pick_without_a_model_is_refused(self) -> None:
        problems = validate_pick(_pick(model_id=None))

        assert any("missing model_id" in p for p in problems), problems

    def test_a_local_pick_may_omit_its_model(self) -> None:
        pick = _pick(needs_kind="local", needs_env=None, model_id=None, provider_type="ollama")

        assert validate_pick(pick) == []

    def test_a_local_pick_may_not_name_a_model(self) -> None:
        """A static model id on a local pick is a claim about someone else's machine."""
        pick = _pick(needs_kind="local", needs_env=None, model_id="phi4:mini")

        problems = validate_pick(pick)

        assert any("names no model" in p for p in problems), problems


class TestDescribeNeeds:
    def test_a_local_pick_says_where_it_is_adopted(self) -> None:
        state, detail = describe_needs(_local_row())

        assert state == "local"
        assert "Local LLM" in detail
        assert "configured" not in detail

    def test_a_configured_server_is_named(self) -> None:
        state, detail = describe_needs(
            _local_row(),
            [{"name": "ollama", "provider_type": "ollama", "base_url": "http://localhost:11434"}],
        )

        assert state == "local"
        assert "ollama is configured" in detail

    def test_a_row_at_the_address_counts_even_typed_differently(self) -> None:
        """The live install shape: llama.cpp registered as an `openai` row at the default address."""
        state, detail = describe_needs(
            _local_row(key="llama-local", provider_name="llama", provider_type="llama"),
            [{"name": "llama", "provider_type": "openai", "base_url": "http://127.0.0.1:8080/v1/"}],
        )

        assert state == "local"
        assert "llama is configured" in detail
