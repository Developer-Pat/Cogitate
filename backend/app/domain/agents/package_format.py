"""THE AGENT PACKAGE FORMAT — the versioned contract, its `requires` block and its ids.

A package (`package.json`) names the format it is written in (`format_version`), what it
needs from the host (`requires`), and — from format 1.1 — its registration number:

```json
{
  "format_version": "1.1",
  "requires": {
    "host": "1.1",
    "desk": ">=0.5.0",
    "kits": ["News Desk"]
  },
  "id": "1b4e28ba-2fa1-11d2-883f-0016d3cca427",
  "parent_id": "9c1f0a2e-4b7d-4e6a-9a51-2f3f5f1c9d20"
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

THE TWO IDS (format 1.1) — lineage, never authority:

- **`id`** (the registration number) is minted ONCE in the character's repo and travels in
  the package. It answers "which character is this?" for the HOST — recognising the same
  character on a reinstall, finding its archive, flagging a fork (same id, another source).
  It is NEVER the application's identity: the desk mints its own `staff_id` and a claim is
  keyed on `(source, handle)`, so a fork keeping this id still gets its own card.
- **`parent_id`** (the paternal id, optional) is the registration number of the character
  this one was cloned from. A clone is its own character with its own id, handle and record —
  the parent only records derivation. Absent means no parent; it is never a zeros sentinel.
- Validation happens here so every reader (the shipped-agent seed, the installer) agrees on
  one answer.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import Any, Optional

# The package formats this host can read. 1.0 carries no registration id; 1.1 requires one.
SUPPORTED_FORMAT_VERSIONS: tuple[str, ...] = ("1.0", "1.1")

_DESK_REQUIREMENT = re.compile(r"^(?:>=)?(\d+\.\d+\.\d+)$")
# A registration number (id / parent_id): one token, 6–64 chars of letters, digits and hyphens.
_ID_PATTERN = re.compile(r"^[0-9A-Za-z][0-9A-Za-z-]{5,63}$")


def mint_package_id() -> str:
    """Mint a registration number for a character's repo (a UUID, lowercase)."""
    return str(uuid.uuid4())


def _parse_id(value: Any, *, where: str) -> Optional[str]:
    """Read one id field: absent/blank → None; anything present must be a real serial."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{where} must be a string (a registration number)")
    text = value.strip()
    if not text:
        return None
    if not _ID_PATTERN.match(text):
        raise ValueError(
            f"{where} {value!r} is not a registration number "
            "(6–64 chars: letters, digits, hyphens; mint one with mint_package_id())"
        )
    if set(text.replace("-", "")) == {"0"}:
        raise ValueError(
            f"{where} {value!r} is a placeholder — leave the field absent when there is no parent"
        )
    return text


def parse_identity(data: Any, *, format_version: str) -> tuple[Optional[str], Optional[str]]:
    """Read `id` and `parent_id` from a manifest. Raises ValueError with the reason.

    Format 1.1 requires `id`; 1.0 may omit it (a package that predates the registration
    number). `parent_id` is always optional and may never equal `id` — a character is not
    its own parent.
    """
    if not isinstance(data, dict):
        raise ValueError("package.json is not an object")
    package_id = _parse_id(data.get("id"), where="id")
    if format_version == "1.1" and package_id is None:
        raise ValueError(
            "format_version 1.1 needs an id — the registration number minted in the "
            "character's repo (mint_package_id())"
        )
    parent_id = _parse_id(data.get("parent_id"), where="parent_id")
    if parent_id is not None and package_id is not None and parent_id == package_id:
        raise ValueError("parent_id cannot equal id — a character is not its own parent")
    return package_id, parent_id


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
