"""The DEFAULT TOOLKIT — what an agent that owns no kit gets.

THE GRANT DEFAULT (the ruling): an agent's surface is the tools GRANTED to the
kits it owns; an agent that owns no kit gets the DEFAULT TOOLKIT's grants. The
default toolkit ships with ZERO tools, so a new agent starts with zero tools
until a kit — or the default toolkit itself — grants some. There is no tier
default: a safe (GRAS) tool nobody granted is not offered and not executed.
"""

import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.collections.models import Collection

logger = logging.getLogger(__name__)

DEFAULT_KIT_NAME = "Default Toolkit"
DEFAULT_KIT_DESCRIPTION = (
    "The toolkit an agent that owns no other kit gets — zero tools until you grant some."
)


async def default_kit_id(db: AsyncSession) -> str | None:
    """The default toolkit's id, or None when it has not been seeded."""
    row = await db.execute(
        select(Collection.id).where(
            Collection.name == DEFAULT_KIT_NAME,
            Collection.entity_type == "tool",
        )
    )
    return row.scalar_one_or_none()


async def seed_default_kit(db: AsyncSession) -> str:
    """Create the default toolkit when missing (idempotent, startup-safe).

    Returns its id. The kit is seeded EMPTY — granting it tools is the user's
    edit, made in the collections UI like any other kit.
    """
    kit_id = await default_kit_id(db)
    if kit_id is not None:
        return kit_id
    kit = Collection(
        id=str(uuid.uuid4()),
        user_key="default",
        name=DEFAULT_KIT_NAME,
        description=DEFAULT_KIT_DESCRIPTION,
        entity_type="tool",
    )
    db.add(kit)
    await db.flush()
    await db.commit()
    logger.info("Seeded the default toolkit (%s)", kit.id)
    return kit.id
