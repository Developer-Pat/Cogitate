"""The readiness verdict — the one thing both screens render.

What these defend:

- a FRESH install reads as unconfigured: no provider, no chat model, and the agents item is
  BLOCKED (the user cannot act yet) rather than "pick a profile" at a page with no profiles;
- the optional runtime item is never counted, so a new user is never told to install Exa's
  runtime to make the app answer;
- once a dialable provider and a chat model resolve, those two items go `ok` on their own.
"""

from sqlalchemy import delete

from app.domain.providers import readiness
from app.infrastructure.database.models import Agent, Capability, Provider


def _item(report: readiness.ReadinessReport, key: str) -> readiness.ReadinessItem:
    item = report.item(key)
    assert item is not None, f"no readiness item {key!r} — the report lost one"
    return item


async def _bare(db) -> None:
    """Delete what a "fresh install" means here, instead of inheriting it.

    The test database is shared and persisted between runs (measured: six provider rows
    survived into a test that assumed none), so every test below names its own starting
    point — the same discipline the setup-offers tests had to adopt.
    """
    for model in (Agent, Provider, Capability):
        await db.execute(delete(model))
    await db.commit()


async def test_a_fresh_install_reads_as_unconfigured(test_session):
    await _bare(test_session)
    report = await readiness.measure(test_session)

    assert report.ready is False
    assert report.remaining == 3, "provider, chat model and agents are all still owed"

    assert _item(report, "provider").state == readiness.UNMET
    assert "No provider yet" in _item(report, "provider").detail

    assert _item(report, "chat").state == readiness.UNMET

    agents = _item(report, "agents")
    assert agents.state == readiness.BLOCKED, (
        "with no chat model the seed is waiting — the copy must not ask the user to pick a "
        "profile that cannot exist yet"
    )
    assert "once a chat model resolves" in agents.detail
    assert "Chester" in agents.detail, "the copy names the shipped agent"
    assert "Bob" not in agents.detail, "Bob and Lois are packages a user installs, not shipped seeds"

    runtime = _item(report, "runtime")
    assert runtime.counted is False, "Exa is a decision, not a requirement"
    assert runtime.state in (readiness.OPTIONAL, readiness.OK)


async def test_a_model_that_carries_its_own_prefix_is_not_prefixed_twice(test_session):
    """The chat detail is the string the route module builds — not `provider/model`.

    Measured on a live install: `deepseek/~deepseek/deepseek-v4-flash-latest answers chat`. The
    row's model already carried its handler, and the detail glued the provider on again.

    The copy says configured, not verified (ruled 2026-12-18, C): no call is made, and the item
    must not read as if the model answered.
    """
    await _bare(test_session)
    test_session.add(
        Provider(
            name="Deepseek",
            display_name="Deepseek",
            provider_type="deepseek",
            base_url="https://api.deepseek.com",
            is_active=True,
            is_default=True,
            config={"default_model": "~deepseek/deepseek-v4-flash-latest"},
        )
    )
    await test_session.commit()

    report = await readiness.measure(test_session)
    chat = _item(report, "chat")
    assert chat.state == readiness.OK

    assert chat.detail.startswith("~deepseek/deepseek-v4-flash-latest is the configured chat model"), (
        chat.detail
    )
    assert "no call is made" in chat.detail, "the item must say what it checked — configured, not verified"
    assert "deepseek/~deepseek/" not in chat.detail


async def test_a_dialable_provider_and_a_chat_model_turn_both_items_ok(test_session):
    await _bare(test_session)
    test_session.add(
        Provider(
            name="llama",
            display_name="Llama",
            provider_type="llama",
            # loopback, so `_is_dialable` holds without a key on this machine or in its .env
            base_url="http://localhost:11434",
            is_active=True,
            is_default=True,
            config={"default_model": "llama3.2"},
        )
    )
    await test_session.commit()

    report = await readiness.measure(test_session)

    assert _item(report, "provider").state == readiness.OK
    assert _item(report, "chat").state == readiness.OK, (
        "a default row carrying config.default_model is what the resolver's last rung reads"
    )
    assert _item(report, "agents").state == readiness.UNMET, (
        "the model answers and no agents exist — the message must say to restart, not wait"
    )
    assert report.remaining == 1


async def test_a_local_class_row_is_dialable_off_loopback_too(test_session, monkeypatch):
    """The container's host model is addressed as host.docker.internal (or a LAN name).

    Measured on the container image: the Setup walk's local-LLM door wrote a `llama` row at
    http://host.docker.internal:8080/v1, the chat item went ok and the provider item stayed
    unmet — "none with a key" — because `_is_dialable` tested the literal loopback instead of
    the provider class. A local-class row is keyless wherever it is addressed; a cloud-typed
    row off the loopback still owes its key.
    """
    monkeypatch.setattr(readiness.env_key_store, "get_key", lambda _type: None)
    monkeypatch.setattr(readiness, "_settings_key", lambda _type: "")

    await _bare(test_session)
    test_session.add(
        Provider(
            name="llama-host-docker-internal",
            display_name="llama-host-docker-internal",
            provider_type="llama",
            base_url="http://host.docker.internal:8080/v1",
            is_active=True,
            is_default=True,
            config={"default_model": "Bonsai-27B-Q1_0.gguf"},
        )
    )
    await test_session.commit()

    report = await readiness.measure(test_session)
    assert _item(report, "provider").state == readiness.OK
    assert _item(report, "chat").state == readiness.OK

    # A keyless cloud-typed row is still unmet.
    await _bare(test_session)
    test_session.add(
        Provider(
            name="Deepseek",
            display_name="Deepseek",
            provider_type="deepseek",
            base_url="https://api.deepseek.com",
            is_active=True,
            is_default=True,
            config={"default_model": "deepseek-flash"},
        )
    )
    await test_session.commit()

    report = await readiness.measure(test_session)
    assert _item(report, "provider").state == readiness.UNMET
    assert "none with a key" in _item(report, "provider").detail


async def test_a_doors_copy_names_the_surface_its_href_opens(test_session):
    """The sentence must name the page the button opens, not a page it used to be.

    Measured on the v0.1.1 release run: the chat item's href had moved to `/setup?tab=model`
    while its copy still said "on the Provider Dashboard" — a page whose Default tab the same
    ruling deleted. The href test stayed green; the copy sent a new user to a door that is gone.
    """
    await _bare(test_session)
    report = await readiness.measure(test_session)

    for item in report.items:
        if item.href.startswith("/setup"):
            assert "Setup" in item.detail, (
                f"{item.key}: the button opens {item.href}, but the copy never names the Setup "
                "page — a detail that names a retired surface is product copy, rendered verbatim"
            )
    assert "Default Model" in _item(report, "chat").detail
