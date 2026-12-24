"""THE AGENT PACKAGE FORMAT — the versioned contract and its `requires` block.

A package (`package.json`) names the format it is written in (`format_version`) and what it
needs from the host (`requires`):

```json
{
  "format_version": "1.0",
  "requires": {
    "host": "1.0",
    "desk": ">=0.5.0",
    "kits": ["News Desk"]
  }
}
```

- **`host`** is the package format contract the host must support. It is the same number as
  `format_version`: a host that cannot read the format refuses the package before anything
  else is attempted. It does NOT track the application's release version.
- **`desk`** (optional) is the minimum version of the application (the desk's `desk.json`
  `application.version`) the package needs — `">=0.5.0"` or a bare `"0.5.0"`, both meaning at
  least that version. A package with no desk need (a system agent) omits it.
- **`kits`** (optional) are kit names the install must already be able to find; a missing one
  is a refusal with a reason at install time.

Validation happens here so every reader (the shipped-agent seed, the installer) agrees on one
answer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

# The package formats this host can read.
SUPPORTED_FORMAT_VERSIONS: tuple[str, ...] = ("1.0",)

_DESK_REQUIREMENT = re.compile(r"^(?:>=)?(\d+\.\d+\.\d+)$")


@dataclass(frozen=True)
class Requires:
    """What a package needs from the host — read and validated, never guessed."""

    host: str
    desk: str | None = None
    kits: tuple[str, ...] = ()


def _version_tuple(version: str, *, subject: str) -> tuple[int, int, int]:
    parts = version.strip().split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise ValueError(f"{subject} {version!r} is not a X.Y.Z version")
    return int(parts[0]), int(parts[1]), int(parts[2])


def parse_requires(raw: Any, *, format_version: str) -> Requires:
    """Read and validate `requires`. Raises ValueError with the reason.

    `host` must be present, must be a supported format, and must agree with `format_version` —
    two versions of the same contract in one file would otherwise drift apart silently.
    """
    if not isinstance(raw, dict):
        raise ValueError(
            "package.json needs a requires block: {\"host\": \"1.0\"} (the package format contract)"
        )

    host = str(raw.get("host") or "").strip()
    if not host:
        raise ValueError("requires.host is required (the package format contract, e.g. '1.0')")
    if host not in SUPPORTED_FORMAT_VERSIONS:
        raise ValueError(
            f"requires.host {host!r} is not a format this host supports "
            f"({', '.join(SUPPORTED_FORMAT_VERSIONS)})"
        )
    if host != format_version:
        raise ValueError(
            f"requires.host {host!r} does not match format_version {format_version!r}"
        )

    desk_raw = raw.get("desk")
    desk: str | None = None
    if desk_raw is not None:
        desk = str(desk_raw).strip()
        if not _DESK_REQUIREMENT.match(desk):
            raise ValueError(
                f"requires.desk {desk_raw!r} is not a minimum version — use '>=0.5.0' or '0.5.0'"
            )

    kits_raw = raw.get("kits")
    kits: tuple[str, ...] = ()
    if kits_raw is not None:
        if not isinstance(kits_raw, list) or not all(
            isinstance(k, str) and k.strip() for k in kits_raw
        ):
            raise ValueError("requires.kits must be a list of kit names")
        kits = tuple(k.strip() for k in kits_raw)

    return Requires(host=host, desk=desk, kits=kits)


def version_satisfies(version: str, requirement: str) -> bool:
    """Whether `version` (X.Y.Z) meets a minimum `requirement` ('>=0.5.0' or '0.5.0')."""
    match = _DESK_REQUIREMENT.match((requirement or "").strip())
    if not match:
        raise ValueError(
            f"{requirement!r} is not a minimum version requirement — use '>=0.5.0' or '0.5.0'"
        )
    return _version_tuple(version, subject="version") >= _version_tuple(
        match.group(1), subject="requirement"
    )
