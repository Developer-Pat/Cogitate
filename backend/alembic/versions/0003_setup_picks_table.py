"""0003 — `setup_picks`, the table the chain never learned to build.

The table arrived on 2026-11-21 (`express_setup.json` is the authority and this is its
loaded copy), four days after the 0001 baseline was generated. No revision creates it:
every install that has it got it from `create_all`, which builds MISSING tables from the
models — so the chain stopped one table short of the schema the application declares.
Measured before this revision: `upgrade head` on an empty database built 53 of 54
tables, and `scripts/alembic_roundtrip.py` reported exactly `create_all only:
['setup_picks']`. That is why the migration chain could not rebuild the schema on its
own, and why a database built by the chain could not start the application.

GUARDED, because every EXISTING install already has the table: `create_all` made it on
the first start after 2026-11-21. The upgrade therefore does nothing when the table is
present — it only records the revision — and creates it only on a database the chain is
building from nothing. A guardless `create_table` would fail on every real install and
take startup down with it, which is the opposite of the point.

The `alter_column` operations autogenerate also offered for the UUID columns of
`agent_tools`, `tool_categories` and friends are NOT here: SQLite reflects a UUID column
as NUMERIC, so that diff is a reflection artifact, not a change in the schema.

The downgrade DROPs the table, and with it the loaded copy of the picks. Unlike 0002's
downgrade nothing is lost for good — `express_setup.json` still ships in the repository
and `load_packaged()` re-seeds the table on the next start — but nothing runs a downgrade
automatically, and nothing should.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-13
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: Union[str, Sequence[str], None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create `setup_picks` — unless `create_all` already did."""
    inspector = sa.inspect(op.get_bind())
    if "setup_picks" in inspector.get_table_names():
        return

    op.create_table(
        "setup_picks",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("key", sa.String(length=80), nullable=False),
        sa.Column("label", sa.String(length=120), nullable=False),
        sa.Column("provider_name", sa.String(length=60), nullable=False),
        sa.Column("provider_type", sa.String(length=60), nullable=False),
        sa.Column("model_id", sa.String(length=200), nullable=True),
        sa.Column("tier", sa.String(length=20), nullable=False),
        sa.Column("needs_kind", sa.String(length=10), nullable=False),
        sa.Column("needs_env", sa.String(length=80), nullable=True),
        sa.Column("needs_url", sa.String(length=300), nullable=True),
        sa.Column("why", sa.Text(), nullable=True),
        sa.Column("verified_on", sa.Date(), nullable=True),
        sa.Column("verified_how", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_setup_picks_key"), "setup_picks", ["key"], unique=True)


def downgrade() -> None:
    """Drop the table and its loaded copy — the packaged file re-seeds it."""
    inspector = sa.inspect(op.get_bind())
    if "setup_picks" not in inspector.get_table_names():
        return
    op.drop_index(op.f("ix_setup_picks_key"), table_name="setup_picks")
    op.drop_table("setup_picks")
