"""0002 — `setup_picks.model_id` may be NULL, for a local pick.

A `local` pick names a server, not a model (2026-12-09): what a local machine runs is whatever the
box has loaded, and the model is chosen from the server's own listing on the Local LLM tab — which
is where a local pick is adopted. Every keyed pick still names its model, and the loader enforces
that (`express_setup.validate_pick`).

A fresh install is unaffected: `create_all` builds the column from the model. This revision exists
for a database the baseline already built, whose column is NOT NULL — the live dev database and
every copy of it the test suite takes.

**The downgrade DESTROYS the picks it cannot keep.** A NULL model cannot become NOT NULL, so it
deletes the `local` picks and then restores the old constraint; it prints each row it removed.
That is structural, not a restore — the packaged file re-seeds the picks on the next start, but
under the OLD contract it could not carry them, so they are gone by design, not by accident.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-09
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Relax `setup_picks.model_id` to NULLABLE. Guarded — `create_all` may have beaten us to it."""
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if "setup_picks" not in inspector.get_table_names():
        return  # a schema that predates the picks table: create_all will build it from the model
    column = next(
        (c for c in inspector.get_columns("setup_picks") if c["name"] == "model_id"), None
    )
    if column is None or column.get("nullable", True):
        return  # already the shape this revision asks for

    with op.batch_alter_table("setup_picks", schema=None) as batch_op:
        batch_op.alter_column(
            "model_id", existing_type=sa.String(length=200), nullable=True
        )
    print("  setup_picks.model_id -> NULLABLE (a local pick names a server, not a model)")


def downgrade() -> None:
    """Restore NOT NULL — deleting the picks that carry no model, and printing each one."""
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    if "setup_picks" not in inspector.get_table_names():
        return
    columns = {c["name"]: c for c in inspector.get_columns("setup_picks")}
    if "model_id" not in columns or not columns["model_id"].get("nullable", True):
        return  # already NOT NULL: the old contract is in force

    homeless = conn.execute(
        sa.text("SELECT key FROM setup_picks WHERE model_id IS NULL ORDER BY key")
    ).fetchall()
    for (key,) in homeless:
        print(f"  ⚠ dropping pick {key!r}: a NULL model cannot exist under the old contract")
    conn.execute(sa.text("DELETE FROM setup_picks WHERE model_id IS NULL"))

    with op.batch_alter_table("setup_picks", schema=None) as batch_op:
        batch_op.alter_column(
            "model_id", existing_type=sa.String(length=200), nullable=False
        )
