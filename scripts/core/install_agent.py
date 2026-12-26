"""Install, uninstall and upgrade agent packages — the host transaction, as a command.

The contract is one JSON object on stdout:

    install(source) → {"key", "status": "created" | "present" | "rejected", "detail", …}
    uninstall(key)  → {"key", "status": "uninstalled" | "absent" | "rejected", "detail", …}
    upgrade(key)    → {"key", "status": "upgraded" | "present" | "rejected", "detail", …}
    export(key)     → {"key", "status": "exported" | "rejected", "path", "files", …}
    import(bundle)  → {"key", "status": "imported" | "rejected", "detail", …}
    self-test(key)  → {"key", "status": "passed" | "failed" | "error", "probes", "failing_probe", …}

`source` is a package directory (read in place) or a git URL (cloned to a temp dir; private
repos use the machine's git credentials). `--ref` selects a tag, branch or commit; `--app`
overrides the application address the install otherwise derives from the required kit's
declarative tool endpoints. `export` / `import` move a character's CAREER (workspace state,
beats, reports, own macros/skills, memory — not the package-owned files) as a `bundle.json` +
files tarball. The installer itself lives in `app.domain.agents.package_install`; the career
bundle in `app.domain.agents.career_bundle`.

Usage:
    uv run python scripts/core/install_agent.py install ~/Projects/cogitate-newshound-bob
    uv run python scripts/core/install_agent.py install https://github.com/Developer-Pat/cogitate-newshound-bob --ref v1.0.0
    uv run python scripts/core/install_agent.py uninstall bob
    uv run python scripts/core/install_agent.py upgrade bob --ref v1.0.1
    uv run python scripts/core/install_agent.py export bob --out ~/bob-career.tar.gz
    uv run python scripts/core/install_agent.py import ~/bob-career.tar.gz [--key bob] [--force]
    uv run python scripts/core/install_agent.py self-test bob [--fresh]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.domain.agents.career_bundle import export_career, import_career  # noqa: E402
from app.domain.agents.package_install import (  # noqa: E402
    install_notice,
    install_package,
    uninstall_package,
    upgrade_package,
)
from app.domain.providers.model_self_test import self_test_agent  # noqa: E402


async def announce(outcome) -> bool:
    """POST the install decision to the running backend's notify bus (best effort).

    The CLI is a separate process, so its bus is not the app's: the announcement travels over
    HTTP to `/api/v1/notifications/announce`. A backend that is not answering is reported on
    stderr — never a silent fallback and never a failed install.
    """
    from app.core.config import backend_base_url

    payload = install_notice(outcome)
    if payload is None:
        return False
    url = f"{backend_base_url()}/api/v1/notifications/announce"
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            response = await client.post(url, json=payload)
        if response.status_code == 200:
            return True
        print(f"notification not sent — {url} answered {response.status_code}", file=sys.stderr)
    except Exception as exc:  # noqa: BLE001 — the install already succeeded
        print(f"notification not sent — {url} unreachable ({exc})", file=sys.stderr)
    return False


async def run(args: argparse.Namespace) -> int:
    from app.core.dependencies import get_db

    sessions = get_db()
    try:
        db = await sessions.__anext__()
        if args.command == "self-test":
            verdict = await self_test_agent(db, args.key, fresh=args.fresh)
            print(json.dumps(verdict.to_dict(), ensure_ascii=False, indent=2))
            return 0 if verdict.passed else 1
        if args.command == "install":
            outcome = await install_package(
                db,
                args.source,
                ref=args.ref,
                app=args.app,
                adopt_archive=args.adopt_archive,
                provider=args.provider,
                model=args.model,
            )
        elif args.command == "uninstall":
            outcome = await uninstall_package(db, args.key, app=args.app)
        elif args.command == "upgrade":
            outcome = await upgrade_package(
                db, args.key, source=args.source, ref=args.ref, app=args.app
            )
        elif args.command == "export":
            outcome = await export_career(db, args.key, args.out)
        else:  # import
            outcome = await import_career(
                db, args.bundle, key=args.key, force=args.force
            )
    finally:
        # close the session generator cleanly — a bare early return leaves the
        # AsyncSession's teardown pending at loop shutdown (stderr noise)
        await sessions.aclose()
    print(json.dumps(outcome.to_dict(), ensure_ascii=False, indent=2))
    if args.command == "install":
        await announce(outcome)
    return 0 if outcome.status != "rejected" else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    install = sub.add_parser("install", help="install a package from a directory or git URL")
    install.add_argument("source", help="a package directory or a git URL")
    install.add_argument("--ref", default=None, help="a tag, branch or commit")
    install.add_argument("--app", default=None, help="the application's base URL (override)")
    install.add_argument(
        "--adopt-archive",
        action="store_true",
        help="attach an archive that carries this package's registration id but came from "
        "another source (a fork) — refused otherwise",
    )
    install.add_argument(
        "--provider",
        default=None,
        help="override the new row's provider (with --model); checked against the provider's "
        "registered models",
    )
    install.add_argument(
        "--model",
        default=None,
        help="override the new row's model (with --provider); checked against the provider's "
        "registered models",
    )

    uninstall = sub.add_parser("uninstall", help="uninstall a package by key (the handle)")
    uninstall.add_argument("key", help="the package key / handle (e.g. bob)")
    uninstall.add_argument("--app", default=None, help="the application's base URL (override)")

    upgrade = sub.add_parser("upgrade", help="upgrade an installed package (owned files only)")
    upgrade.add_argument("key", help="the package key / handle (e.g. bob)")
    upgrade.add_argument("--source", default=None, help="a new source (default: the lockfile's)")
    upgrade.add_argument("--ref", default=None, help="a tag, branch or commit")
    upgrade.add_argument("--app", default=None, help="the application's base URL (override)")

    export = sub.add_parser("export", help="write a career bundle (tarball) for an installed package")
    export.add_argument("key", help="the package key / handle (e.g. bob)")
    export.add_argument("--out", required=True, help="the .tar.gz path to write")

    restore = sub.add_parser("import", help="restore a career bundle into an installed agent")
    restore.add_argument("bundle", help="a career bundle .tar.gz")
    restore.add_argument("--key", default=None, help="the target agent's key (default: match by package id)")
    restore.add_argument("--force", action="store_true", help="replace an existing career in the target workspace")

    self_test = sub.add_parser(
        "self-test", help="run the POST (self-test) for the agent's configured model"
    )
    self_test.add_argument("key", help="the agent key / handle (e.g. bob)")
    self_test.add_argument(
        "--fresh",
        action="store_true",
        help="ignore a cached verdict for this (provider, model, suite) and probe again",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    return asyncio.run(run(build_parser().parse_args(argv)))


if __name__ == "__main__":
    sys.exit(main())
