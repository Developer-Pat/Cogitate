"""0005 — one collection name per user: `ix_collections_name_user` becomes UNIQUE.

`create_collection` had no uniqueness check and every index on `collections` was
non-unique, so the API made a second collection with a name that already existed and
the pickers listed two rows with the same label. Measured on the live database
2026-12-21: 8 collections, 0 duplicate names — the unique index lands clean.

GUARDED, because the paths reach this state differently:

- a database that predates this revision carries `ix_collections_name_user` with
  `unique=0`, built by `0001` (or by an old `create_all`): the upgrade drops it and
  recreates it UNIQUE;
- a fresh install built by `create_all` after the model change already has the UNIQUE
  index: the upgrade finds it unique and does nothing (it is stamped at head anyway);
- a database built by the chain alone may have no `collections` table at all (the
  startup seam's tests build such a shell): the revision records itself and touches
  nothing — `create_all` builds the table WITH the unique index later.

The downgrade puts the old non-unique index back under the same name, so
`0001`'s own downgrade still finds the index it drops.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-21
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0005"
down_revision: Union[str, Sequence[str], None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_INDEX = "ix_collections_name_user"


def _name_index():
    """The index as the inspector reports it, or None.

    None covers both "no such index" and "no collections table" — the caller tells
    the two apart by asking the inspector for the table.
    """
    inspector = sa.inspect(op.get_bind())
    if "collections" not in inspector.get_table_names():
        return None
    for index in inspector.get_indexes("collections"):
        if index["name"] == _INDEX:
            return index
    return None


def _has_collections_table() -> bool:
    return "collections" in sa.inspect(op.get_bind()).get_table_names()


def upgrade() -> None:
    """Make the (user_key, name) index UNIQUE, unless it already is."""
    if not _has_collections_table():
        return
    index = _name_index()
    if index is not None and index.get("unique"):
        return
    if index is not None:
        op.drop_index(_INDEX, table_name="collections")
    op.create_index(_INDEX, "collections", ["user_key", "name"], unique=True)


def downgrade() -> None:
    """Put the old non-unique index back under the same name."""
    if not _has_collections_table():
        return
    index = _name_index()
    if index is None:
        return
    if index.get("unique"):
        op.drop_index(_INDEX, table_name="collections")
        op.create_index(_INDEX, "collections", ["user_key", "name"], unique=False)
