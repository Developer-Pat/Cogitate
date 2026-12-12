"""The leak warning's own test — a guard nobody has seen fire is a guess.

WHY THIS FILE EXISTS
--------------------
`conftest.py` removes the temporary installation at two points (the engine
fixture's teardown, then interpreter exit) and used to do it with
`ignore_errors=True` alone: a removal that failed left the sandbox behind and
said nothing, so 57 roots and 248 MB accumulated in /tmp before anyone counted
them. The removal now READS BACK what it did and reports a survivor as a
warning. That report is what this file pins — each branch of it, plus the
silence on the ordinary path, so a future edit cannot quietly turn the warning
back into a no-op.

HOW IT IS DRIVEN
----------------
Through `tests.conftest`, which pytest has ALREADY imported — importing it again
returns the same module, so no second sandbox is built and the environment is
not re-pointed. `TEST_ROOT` is monkeypatched to a directory of this test's own,
which is also why the function must stay in conftest: an external-gate probe
copies conftest.py into a bare temporary directory, so a sibling-module import
would break it (measured: the unit group went red on exactly that).

The failure is FORCED, never waited for: `shutil.rmtree` is replaced by a fake
that refuses once and then does nothing, which is exactly the real sequence (a
first refusal that names the holder, then a best-effort retry that leaves the
survivors). A test that waited for a genuine permission error would depend on
the runner not being root and on the filesystem's own behaviour.
"""

from __future__ import annotations

import os
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

from tests import conftest as cf


def _sandbox(tmp_path: Path) -> Path:
    """A small stand-in for the test installation: a data dir with a database in it."""
    root = tmp_path / "cogitate-test-synthetic"
    (root / "data").mkdir(parents=True)
    (root / "data" / "cogitate.db").write_text("rows", encoding="utf-8")
    return root


def _refusing_rmtree(held: Path):
    """The real sequence: refuse once naming `held`, then leave everything behind."""

    def fake_rmtree(path, ignore_errors: bool = False):
        if ignore_errors:
            return None  # the best-effort retry — the survivors stay
        raise OSError(16, "Device or resource busy", str(held))

    return fake_rmtree


def test_a_clean_removal_is_silent_and_takes_the_root(tmp_path, monkeypatch):
    """The ordinary path: gone, and no warning about a problem that did not happen."""
    root = _sandbox(tmp_path)
    monkeypatch.setattr(cf, "TEST_ROOT", str(root))
    monkeypatch.setattr(cf, "_leaks_reported", set())

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        cf._cleanup_test_db()

    assert not root.exists(), "the whole installation is one removal"
    assert caught == [], f"a clean removal reported {[str(w.message) for w in caught]}"


def test_an_already_absent_root_is_not_an_event(tmp_path, monkeypatch):
    """The teardown runs twice; the second call must be quiet, not a crash."""
    monkeypatch.setattr(cf, "TEST_ROOT", str(tmp_path / "never-existed"))
    monkeypatch.setattr(cf, "_leaks_reported", set())

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        cf._cleanup_test_db()

    assert caught == []


def test_a_refusal_names_the_holder_and_the_files_that_survived(tmp_path, monkeypatch):
    """The report is the point: WHICH file stopped it, and WHAT is still there."""
    root = _sandbox(tmp_path)
    held = root / "data" / "cogitate.db"
    monkeypatch.setattr(cf, "TEST_ROOT", str(root))
    monkeypatch.setattr(cf, "_leaks_reported", set())
    monkeypatch.setattr(cf.shutil, "rmtree", _refusing_rmtree(held))

    with pytest.warns(cf.TestInstallationLeakWarning) as record:
        cf._cleanup_test_db()

    message = str(record[0].message)
    assert str(root) in message, "the warning names the installation that stayed"
    assert str(held) in message, "the refusal names the file it stopped at"
    assert "data/cogitate.db" in message, "the survivors are listed relative to the root"
    assert "a leak, not a" in message, "the warning says what it means for the next run"


def test_a_refusal_is_reported_once_per_process(tmp_path, monkeypatch):
    """Teardown, then interpreter exit: one warning per root, not two from `<sys>:0`."""
    root = _sandbox(tmp_path)
    monkeypatch.setattr(cf, "TEST_ROOT", str(root))
    reported: set[str] = set()
    monkeypatch.setattr(cf, "_leaks_reported", reported)
    monkeypatch.setattr(
        cf.shutil, "rmtree", _refusing_rmtree(root / "data" / "cogitate.db")
    )

    with pytest.warns(cf.TestInstallationLeakWarning):
        cf._cleanup_test_db()

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        cf._cleanup_test_db()

    assert caught == [], "the second call re-reported a root it had already named"
    assert reported == {str(root)}


def test_a_refusal_that_leaves_nothing_reachable_names_its_entries(tmp_path, monkeypatch):
    """The other detail branch: no files to list, so name the entries instead of nothing."""
    root = tmp_path / "cogitate-test-empty"
    root.mkdir()
    monkeypatch.setattr(cf, "TEST_ROOT", str(root))
    monkeypatch.setattr(cf, "_leaks_reported", set())
    monkeypatch.setattr(
        cf.shutil, "rmtree", _refusing_rmtree(root / "somewhere")
    )

    with pytest.warns(cf.TestInstallationLeakWarning) as record:
        cf._cleanup_test_db()

    assert "nothing reachable inside" in str(record[0].message)


def test_a_conftest_that_fails_to_import_still_takes_its_root(tmp_path):
    """THE IMPORT WINDOW: the root exists, and the cleanup is already registered there.

    The sandbox is created at import and removed at interpreter exit — so a conftest that
    fails to IMPORT leaves the root behind unless the registration sits beside the creation.
    It did not: `atexit.register` lived ~200 lines below the `mkdtemp`, and one broken
    intermediate conftest left three roots / 28 KB, silently, because the reporter was
    registered AFTER the failure it exists to report.

    HOW THIS IS PROVED, without trusting the file's current line numbers: a COPY of the
    real conftest is run as a script with a failure injected at an anchor that used to sit
    inside that window — `_Paths.trash_dir = Path(TEST_ROOT) / "trash"`, just below the app
    import — and with `mkdtemp` aimed at a directory this test can inspect. The copy must
    die at the anchor (asserted, so a moved anchor fails loudly rather than passing empty)
    and must leave NOTHING behind.

    Run as a script and not through pytest on purpose: this is about module-level code and
    what `atexit` does when that module dies, which a collected conftest would blur into a
    collection error.
    """
    source = Path(cf.__file__).read_text(encoding="utf-8")

    anchor = '_Paths.trash_dir = Path(TEST_ROOT) / "trash"'
    assert anchor in source, (
        "the probe's anchor moved — pick a line that is still inside the import window "
        "(after the root is created, before the old registration point at the file's end)"
    )

    roots = tmp_path / "roots"
    roots.mkdir()
    probe_dir = tmp_path / "probe"
    probe_dir.mkdir()

    copy = (
        source.replace(
            'TEST_ROOT = tempfile.mkdtemp(prefix="cogitate-test-")',
            f'TEST_ROOT = tempfile.mkdtemp(prefix="cogitate-test-", dir={str(roots)!r})',
        ).replace(
            anchor,
            anchor + '\nraise RuntimeError("IMPORT WINDOW PROBE")',
        )
    )
    assert 'dir=' in copy and "IMPORT WINDOW PROBE" in copy
    script = probe_dir / "conftest.py"
    script.write_text(copy, encoding="utf-8")

    # cwd = the backend root, so `app` resolves exactly as it does for the real conftest.
    backend_root = Path(cf.__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=str(backend_root),
        capture_output=True,
        text=True,
        timeout=120,
        env=os.environ.copy(),
    )

    assert result.returncode != 0, "the probe was supposed to fail at its injected raise"
    assert "IMPORT WINDOW PROBE" in result.stderr, (
        f"the injected failure did not fire — the probe proved nothing.\n{result.stderr[-2000:]}"
    )
    survived = sorted(p.name for p in roots.iterdir())
    assert survived == [], (
        "the conftest died between creating its root and registering the cleanup, and the "
        f"root survived: {survived}"
    )
