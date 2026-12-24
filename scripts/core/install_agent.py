"""Install, uninstall and upgrade agent packages — the host transaction, as a command.

The contract is one JSON object on stdout:

    install(source) → {"key", "status": "created" | "present" | "rejected", "detail", …}
    uninstall(key)  → {"key", "status": "uninstalled" | "absent" | "rejected", "detail", …}
    upgrade(key)    → {"key", "status": "upgraded" | "present" | "rejected", "detail", …}

`source` is a package directory (read in place) or a git URL (cloned to a temp dir; private
repos use the machine's git credentials). `--ref` selects a tag, branch or commit; `--app`
overrides the application address the install otherwise derives from the required kit's
declarative tool endpoints. The installer itself lives in
`app.domain.agents.package_install`.

Usage:
    uv run python scripts/core/install_agent.py install ~/Projects/cogitate-newshound-bob
    uv run python scripts/core/install_agent.py install https://github.com/Developer-Pat/cogitate-newshound-bob --ref v1.0.0
    uv run python scripts/core/install_agent.py uninstall bob
    uv run python scripts/core/install_agent.py upgrade bob --ref v1.0.1
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from app.domain.agents.package_install import (  # noqa: E402
    install_package,
    uninstall_package,
    upgrade_package,
)


async def run(args: argparse.Namespace) -> int:
    from app.core.dependencies import get_db

    async for db in get_db():
        if args.command == "install":
            outcome = await install_package(
                db,
                args.source,
                ref=args.ref,
                app=args.app,
                adopt_archive=args.adopt_archive,
            )
        elif args.command == "uninstall":
            outcome = await uninstall_package(db, args.key, app=args.app)
        else:
            outcome = await upgrade_package(
                db, args.key, source=args.source, ref=args.ref, app=args.app
            )
        print(json.dumps(outcome.to_dict(), ensure_ascii=False, indent=2))
        return 0 if outcome.status not in ("rejected",) else 1
    return 1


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

    uninstall = sub.add_parser("uninstall", help="uninstall a package by key (the handle)")
    uninstall.add_argument("key", help="the package key / handle (e.g. bob)")
    uninstall.add_argument("--app", default=None, help="the application's base URL (override)")

    upgrade = sub.add_parser("upgrade", help="upgrade an installed package (owned files only)")
    upgrade.add_argument("key", help="the package key / handle (e.g. bob)")
    upgrade.add_argument("--source", default=None, help="a new source (default: the lockfile's)")
    upgrade.add_argument("--ref", default=None, help="a tag, branch or commit")
    upgrade.add_argument("--app", default=None, help="the application's base URL (override)")
    return parser


def main(argv: list[str] | None = None) -> int:
    return asyncio.run(run(build_parser().parse_args(argv)))


if __name__ == "__main__":
    sys.exit(main())
