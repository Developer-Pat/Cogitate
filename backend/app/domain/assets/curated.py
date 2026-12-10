"""The curated image pool → the served store: ONE additive copy path.

Two callers share the policy, so they cannot drift:

- **the first-boot seed** (`seed_curated_images_once`, called from the lifespan) — a fresh
  install has never had the set, and without it the Image Management page and the agent
  profile picker offer nothing of the shipped images. The only files that used to arrive
  were the two faces `agents.shipped._ensure_face` copies as a side effect of seeding Bob
  and Lois — which is why a stranger's install showed 2 of 15.
- **`POST /images/restore-curated`** — the user's recovery press, after deleting curated
  images on purpose.

**Additive, missing-files-only.** A file the user replaced keeps the user's version; an
upload is never touched; a curated image the user deleted is not silently brought back.

**ONCE per install, not once per start.** Deletion of a curated image is allowed (the
2026-08-11 doctrine), so an additive copy at every boot would resurrect exactly the
deletion it permits — the store would argue with the person curating it. `system_flags`
carries the marker instead, the same way the shipped macro packs and the external-access
flag record their own one-time work. The consequence to know: a release that ADDS a
curated image reaches an existing install through the restore press (or a reinstall), not
by a boot copy.
"""

from __future__ import annotations

import logging
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models import SystemFlag

logger = logging.getLogger(__name__)

CURATED_IMAGES_SEEDED_FLAG = "curated_images_seeded"


def curated_images_dir() -> Path:
    """The git-tracked pool (`assets/agent-images/`) — the source of truth."""
    from app.core.config import Paths, get_settings

    return Paths.from_settings(get_settings()).agent_images_dir


def profile_images_dir() -> Path:
    """The runtime store (`data/profile_images/`), served at `/static`."""
    from app.core.config import get_settings

    return Path(get_settings().profile_images_dir)


def copy_missing(curated_dir: Path | str, store_dir: Path | str) -> tuple[list[str], int]:
    """Copy every curated png the store does not already have.

    Returns ``(copied_filenames, skipped_count)`` — the shape the restore endpoint
    reports, so both callers speak the same language.
    """
    curated_dir = Path(curated_dir)
    store_dir = Path(store_dir)
    if not curated_dir.is_dir():
        return [], 0
    store_dir.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    skipped = 0
    for source in sorted(curated_dir.glob("*.png")):
        target = store_dir / source.name
        if target.exists():
            skipped += 1
            continue
        target.write_bytes(source.read_bytes())
        copied.append(source.name)
    return copied, skipped


async def seed_once(db: AsyncSession) -> list[str] | None:
    """Seed the store from the pool, once per install. ``None`` when it already ran.

    The marker is written even when the pool copies nothing (a stripped distribution),
    so a boot cannot loop over work that has no input — but a pool that is ABSENT is not
    marked, so an install that gains the assets later can still seed.
    """
    flag = await db.get(SystemFlag, CURATED_IMAGES_SEEDED_FLAG)
    if flag is not None:
        return None
    curated = curated_images_dir()
    if not curated.is_dir():
        logger.info("curated image pool not present at %s — nothing to seed", curated)
        return None
    copied, skipped = copy_missing(curated, profile_images_dir())
    db.add(SystemFlag(key=CURATED_IMAGES_SEEDED_FLAG, value=str(len(copied))))
    await db.commit()
    logger.info(
        "curated images seeded once per install — %d copied, %d already present",
        len(copied),
        skipped,
    )
    return copied


async def seed_curated_images_once() -> None:
    """The boot hook: its own session, and never a reason a boot fails."""
    from app.core.database import AsyncSessionLocal

    try:
        async with AsyncSessionLocal() as db:
            await seed_once(db)
    except Exception:  # noqa: BLE001 — a missing picture must not stop the app
        logger.exception(
            "curated image seed failed — the store is empty until the restore press runs"
        )
