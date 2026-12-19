"""The monitor queue endpoints must survive a corrupt file.

`get_workflow_toasts` and `get_workflow_products` used to import `json` INSIDE
the `try` whose `except` names `json.JSONDecodeError` — so the handler could
raise `UnboundLocalError` while handling the error it was written for, and the
endpoint answered 500 instead of an honest empty list. The import is module
level now; these tests pin the error path it guards.

Called directly rather than over HTTP: the FastAPI decorator returns the
function unchanged, and the only dependency is `Paths.from_settings`, which
the fixture redirects at a tmp dir.
"""

from types import SimpleNamespace

import importlib
import json
from datetime import datetime, timedelta, timezone

import pytest

from app.core.config import Paths

# The package's __init__ binds `workflow_router` to the ROUTER OBJECT, which shadows
# the submodule of the same name — importlib is the only reliable way to the module.
wr = importlib.import_module("app.workflows.api.workflow_router")


def _stamp(days_ago: float) -> str:
    """An ISO Z timestamp a given number of days before now (the TTL tests are relative to now)."""
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat().replace("+00:00", "Z")


@pytest.fixture(autouse=True)
def _monitor_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(
        Paths, "from_settings", lambda settings: SimpleNamespace(monitor_dir=tmp_path)
    )
    return tmp_path


async def test_a_corrupt_toasts_file_reads_as_empty(tmp_path):
    (tmp_path / "toasts.json").write_text("{ not json", encoding="utf-8")
    assert await wr.get_workflow_toasts() == {"toasts": [], "total": 0}


async def test_a_corrupt_products_file_reads_as_empty(tmp_path):
    (tmp_path / "products.json").write_text("[unterminated", encoding="utf-8")
    assert await wr.get_workflow_products() == {"products": [], "total": 0}


async def test_a_json_object_that_is_not_a_list_reads_as_empty(tmp_path):
    # the isinstance guard: an older or hand-edited file must not iterate keys
    (tmp_path / "toasts.json").write_text('{"toast": 1}', encoding="utf-8")
    assert await wr.get_workflow_toasts() == {"toasts": [], "total": 0}


async def test_a_failing_json_import_is_not_masked(monkeypatch, tmp_path):
    """The defect this file exists for, reproduced exactly.

    `import json` used to live INSIDE the try, so the except clause's
    `json.JSONDecodeError` was evaluated against a local that the failing
    statement was supposed to bind — UnboundLocalError replaced the real
    failure. Making the import fail shows it: the old shape raises, the new
    one reads the file as if nothing happened.
    """
    import builtins

    real_import = builtins.__import__

    def failing_import(name, *args, **kwargs):
        if name == "json":
            raise ImportError("json is unavailable")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", failing_import)
    (tmp_path / "toasts.json").write_text(
        json.dumps([{"created_at": _stamp(0.1)}]), encoding="utf-8"
    )
    payload = await wr.get_workflow_toasts()
    assert payload["total"] == 1


async def test_a_valid_queue_still_parses_and_filters(tmp_path):
    older, newer = _stamp(3), _stamp(1)
    (tmp_path / "toasts.json").write_text(
        json.dumps([{"created_at": older}, {"created_at": newer}]), encoding="utf-8"
    )
    payload = await wr.get_workflow_toasts(since=_stamp(2))
    assert payload["total"] == 1
    assert payload["toasts"][0]["created_at"] == newer


async def test_an_expired_queue_entry_is_not_returned(tmp_path):
    """The TTL (2026-12-19, ruled A): an entry older than the window never announces itself —
    the August backlog read as new news on 2026-12-18."""
    stale, fresh = _stamp(30), _stamp(1)
    (tmp_path / "toasts.json").write_text(
        json.dumps([
            {"created_at": fresh, "title": "fresh product"},
            {"created_at": stale, "title": "old product"},
        ]),
        encoding="utf-8",
    )
    payload = await wr.get_workflow_toasts()
    assert payload["total"] == 1
    assert payload["toasts"][0]["title"] == "fresh product"


async def test_an_entry_with_no_created_at_is_kept(tmp_path):
    (tmp_path / "toasts.json").write_text(
        json.dumps([{"title": "undated"}, {"created_at": "not-a-date", "title": "garbled"}]),
        encoding="utf-8",
    )
    payload = await wr.get_workflow_toasts()
    assert payload["total"] == 2
