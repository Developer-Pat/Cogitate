"""Every packaged express pick must name a model its OWN row can dial.

Measured on the first genuine install (2026-12-08): `openrouter-deepseek` carried
`~deepseek/deepseek-v4-flash-latest` onto an `openrouter` row. A leading `~` is litellm's
"call this provider directly" form (`litellm_route.litellm_model_string` honours it), so the
pick asked for DeepSeek's own credentials — the very key the press had just *not* collected —
and the first chat turn died with `LLM Provider NOT provided`. Readiness stayed green
throughout, because it counts a provider that can be dialled, not a model that can answer.

The rule this pins: a `~provider/...` id is legal ONLY on that provider's own row. OpenRouter
does not list the id at all (`deepseek/deepseek-v4-flash` is the model, and it answers).
"""

from app.domain.providers.express_setup import packaged_picks


class TestPackagedPicks:
    def test_the_pack_is_valid(self) -> None:
        assert packaged_picks()

    def test_a_tilde_id_sits_only_on_its_own_provider_row(self) -> None:
        offenders = []
        for pick in packaged_picks():
            model_id = pick["model_id"]
            if not model_id.startswith("~"):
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
