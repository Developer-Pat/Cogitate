"""The notifications test endpoint — publishes through the real bus."""

import pytest

import app.api.v1.notifications_router as notifications_router
from app.api.v1.notifications_router import NotificationsTestPayload

# the endpoint's name collides with pytest's test_* collection — call
# it through a non-test_* alias
call_test_notification = notifications_router.test_notification


@pytest.mark.asyncio
async def test_test_notification_publishes(monkeypatch):
    published = {}

    class FakePublish:
        def __init__(self, spy):
            self.spy = spy

        def __call__(self, topic, payload=None):
            self.spy["topic"] = topic
            self.spy["payload"] = payload

    monkeypatch.setattr(
        "app.domain.messaging.services.publish",
        FakePublish(published),
    )
    result = await call_test_notification(
        NotificationsTestPayload(
            title="Severe weather warning",
            message="staying put",
            type="error",
            sticky=True,
            from_="system",
        )
    )
    assert result["ok"] is True
    assert result["sticky"] is True
    assert published["topic"] == "notify:test"
    assert published["payload"]["sticky"] is True
    assert published["payload"]["type"] == "error"
    assert published["payload"]["from"] == "system"


@pytest.mark.asyncio
async def test_test_notification_rejects_bad_type():
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        NotificationsTestPayload(title="x", type="loud")


@pytest.mark.asyncio
async def test_announce_publishes_on_its_own_kind_topic(monkeypatch):
    """The install's own decision — a real announcement, not the test affordance."""
    published = {}

    class FakePublish:
        def __call__(self, topic, payload=None):
            published["topic"] = topic
            published["payload"] = payload

    monkeypatch.setattr("app.domain.messaging.services.publish", FakePublish())
    result = await notifications_router.announce_notification(
        notifications_router.NotificationsAnnouncePayload(
            title="Bob installed",
            message="model: deepseek / deepseek-flash — matched the package's model need",
            type="success",
            kind="agent-install",
        )
    )
    assert result["ok"] is True
    assert published["topic"] == "notify:agent-install"
    assert published["payload"]["type"] == "success"
    assert published["payload"]["kind"] == "agent-install"
    assert published["payload"]["from"] == "system"


def test_announce_kind_is_a_plain_topic_segment():
    """`kind` becomes `notify:<kind>` — only lowercase, digits, `_` and `-` are accepted."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        notifications_router.NotificationsAnnouncePayload(title="x", kind="agent install!")
