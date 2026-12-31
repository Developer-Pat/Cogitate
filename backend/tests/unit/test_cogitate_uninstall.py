"""`./cogitate.sh uninstall` — the way back from an install, and its two tiers.

The launcher's install leaves git-ignored state in the tree (.venv, frontend/node_modules, the
production build, logs, .pids) plus the installation's OWN data (the database, data/, each agent's
workspace, .env). The command's contract, pinned here:

* the DEFAULT removes the toolchain only — the data is kept, because none of it can be rebuilt;
* `--purge` removes the data too, and says so before it acts;
* nothing is removed without a confirmation — a pipe has none, so it refuses and names `--yes`;
* `--dry-run` prints the inventory and touches nothing;
* a tree that is not Cogitate's is refused before anything is removed.

Every test runs a COPY of the real `cogitate.sh` inside a temporary tree, so the subject is the
shipped script and the repo under test is never touched.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from app.core.config import Paths

REPO_ROOT = Path(str(Paths.root))
SCRIPT = REPO_ROOT / "cogitate.sh"

TOOLCHAIN = [
    ".venv",
    "frontend/node_modules",
    "frontend/dist",
    "logs",
    "backend/logs",
    ".pids",
]
DATA = [".env", "cogitate.db", "data", ".hermes", ".exa-workspace", "agent-archive"]

pytestmark = pytest.mark.skipif(
    shutil.which("bash") is None or not SCRIPT.is_file(),
    reason="needs bash and the launcher script",
)


def _install_fixture(root: Path) -> Path:
    """A tree shaped like an install: the launcher, the source markers, and both tiers."""
    script = root / "cogitate.sh"
    shutil.copy2(SCRIPT, script)
    (root / "pyproject.toml").write_text("[project]\nname = 'cogitate'\n")
    (root / "backend" / "app").mkdir(parents=True)
    (root / "backend" / "app" / "main.py").write_text("app = None\n")
    (root / "frontend").mkdir(exist_ok=True)

    for rel in TOOLCHAIN:
        path = root / rel
        path.mkdir(parents=True, exist_ok=True)
        (path / "payload").write_bytes(b"x" * 2048)
    (root / "backend" / "logs").mkdir(parents=True, exist_ok=True)
    (root / "backend" / "logs" / "console.log").write_text("log\n")

    for rel in DATA:
        path = root / rel
        if path.suffix:  # a file (.env, cogitate.db)
            path.write_text("x")
        else:
            path.mkdir(parents=True, exist_ok=True)
            (path / "payload").write_text("x")
    (root / "data" / "test-runs" / "one").mkdir(parents=True, exist_ok=True)
    (root / "agents" / "bob").mkdir(parents=True, exist_ok=True)
    (root / "agents" / "bob" / "cognitive_memory.db").write_text("x")
    (root / "agents" / ".gitkeep").write_text("")
    return script


def _run(script: Path, *args: str):
    return subprocess.run(
        ["bash", str(script), *args],
        cwd=script.parent,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_the_dry_run_lists_and_touches_nothing(tmp_path):
    script = _install_fixture(tmp_path)

    result = _run(script, "uninstall", "--dry-run", "--yes")

    assert result.returncode == 0, result.stdout + result.stderr
    assert ".venv" in result.stdout
    assert "nothing was removed" in result.stdout
    assert (tmp_path / ".venv" / "payload").exists()
    assert (tmp_path / "cogitate.db").exists()


def test_the_default_removes_the_toolchain_and_keeps_the_data(tmp_path):
    script = _install_fixture(tmp_path)

    result = _run(script, "uninstall", "--yes")

    assert result.returncode == 0, result.stdout + result.stderr
    for rel in TOOLCHAIN:
        assert not (tmp_path / rel).exists(), f"{rel} was not removed"
    # THE HALF THAT CANNOT BE REBUILT
    for rel in DATA:
        assert (tmp_path / rel).exists(), f"{rel} must survive a plain uninstall"
    assert (tmp_path / "agents" / "bob" / "cognitive_memory.db").exists()
    assert "Your data is still here" in result.stdout
    # the source tree is not the command's business
    assert (tmp_path / "pyproject.toml").exists()


def test_purge_removes_the_data_too_but_leaves_the_source_tree(tmp_path):
    script = _install_fixture(tmp_path)

    result = _run(script, "uninstall", "--purge", "--yes")

    assert result.returncode == 0, result.stdout + result.stderr
    for rel in TOOLCHAIN + DATA:
        assert not (tmp_path / rel).exists(), f"{rel} was not removed by --purge"
    assert not (tmp_path / "agents" / "bob").exists()
    # the tracked marker in agents/ stays, so a purge does not dirty the source tree
    assert (tmp_path / "agents" / ".gitkeep").exists()
    assert (tmp_path / "pyproject.toml").exists()
    assert (tmp_path / "frontend").exists()


def test_a_pipe_without_yes_removes_nothing(tmp_path):
    """A pipe has nobody to ask — the command refuses and names the flag instead of assuming."""
    script = _install_fixture(tmp_path)

    result = _run(script, "uninstall")

    assert result.returncode != 0
    assert (tmp_path / ".venv" / "payload").exists()
    assert (tmp_path / "cogitate.db").exists()
    assert "--yes" in result.stdout + result.stderr


def test_a_tree_that_is_not_cogitate_is_refused(tmp_path):
    """A wrong cwd must not prune an unrelated directory."""
    script = tmp_path / "cogitate.sh"
    shutil.copy2(SCRIPT, script)
    (tmp_path / ".venv").mkdir()
    (tmp_path / ".venv" / "payload").write_text("x")

    result = _run(script, "uninstall", "--yes")

    assert result.returncode != 0
    assert "not a Cogitate tree" in result.stdout + result.stderr
    assert (tmp_path / ".venv" / "payload").exists()


def test_an_unknown_option_is_refused(tmp_path):
    script = _install_fixture(tmp_path)

    result = _run(script, "uninstall", "--nuke", "--yes")

    assert result.returncode == 2
    assert "unknown option" in result.stdout + result.stderr
    assert (tmp_path / ".venv" / "payload").exists()


def test_the_help_names_the_command():
    result = subprocess.run(
        ["bash", str(SCRIPT), "help"], capture_output=True, text=True, timeout=60
    )

    assert result.returncode == 0
    assert "uninstall" in result.stdout
