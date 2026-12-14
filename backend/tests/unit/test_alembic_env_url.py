"""The alembic URL rule: a caller's URL wins, settings only fill the gap.

The regression this locks: `alembic/env.py` used to overwrite `sqlalchemy.url`
unconditionally from `settings.database_url`. The throwaway gates set that option
to a temp file, so their `downgrade` ran against the live `cogitate.db` — it
deleted the null-model setup picks and left the database at revision 0001, and
every later startup died on NOT NULL.

`env.py` is an executed script, not an importable module: alembic injects
`context` and the module runs migrations at the bottom. The helper below executes
it with a stub context in OFFLINE mode, so it resolves the URL and configures
without opening a single connection.
"""

import contextlib
import sys
from types import ModuleType

from alembic.config import Config

from app.core.config import Paths, get_settings

ENV_PY = Paths().alembic_dir / "env.py"


class _StubContext:
    """Offline-mode stand-in: records `configure`, runs nothing.

    `env.py` starts with `config = context.config`, so the stub carries the
    Config the test handed in — the same object env.py will set the URL on.
    """

    def __init__(self, config: Config) -> None:
        self.config = config
        self.configured: dict = {}
        self.ran = False

    def is_offline_mode(self) -> bool:
        return True

    def configure(self, **kwargs) -> None:
        self.configured = kwargs

    def begin_transaction(self):
        return contextlib.nullcontext()

    def run_migrations(self) -> None:
        self.ran = True


def _resolve(config: Config) -> tuple[str, _StubContext]:
    """Execute env.py against `config`; return the URL alembic would open.

    `env.py` does `from alembic import context`, which rebinds the name to the real
    proxy module — useless outside alembic's runner, where its `config` attribute
    only exists during a migration. Swapping `sys.modules["alembic"]` for one call
    makes that import resolve to the stub instead, and restores it after.
    """
    ctx = _StubContext(config)
    namespace = {"context": ctx, "__file__": str(ENV_PY), "__name__": "alembic_env"}

    fake_alembic = ModuleType("alembic")
    fake_alembic.context = ctx  # type: ignore[attr-defined]
    real_alembic = sys.modules.get("alembic")
    sys.modules["alembic"] = fake_alembic
    try:
        exec(compile(ENV_PY.read_text(), str(ENV_PY), "exec"), namespace)  # noqa: S102
    finally:
        if real_alembic is not None:
            sys.modules["alembic"] = real_alembic
        else:
            sys.modules.pop("alembic", None)
    return config.get_main_option("sqlalchemy.url") or "", ctx


def test_a_callers_url_wins_over_the_apps_settings(tmp_path):
    """A gate that names a throwaway file migrates THAT file, never the app's."""
    throwaway = tmp_path / "throwaway.db"
    named = f"sqlite:///{throwaway}"
    config = Config()
    config.set_main_option("sqlalchemy.url", named)

    resolved, ctx = _resolve(config)

    assert resolved == named
    assert ctx.configured["url"] == named, "alembic would have opened a different database"
    assert ctx.ran, "offline mode should still run_migrations(); the stub records the call"


def test_without_a_named_url_the_apps_database_is_resolved():
    """The CLI path (`alembic upgrade head`) still migrates what the app opens."""
    config = Config()

    resolved, ctx = _resolve(config)

    assert "+aiosqlite" not in resolved, "alembic drives a synchronous engine"
    assert resolved == get_settings().database_url.replace("+aiosqlite", "")
    assert ctx.configured["url"] == resolved
