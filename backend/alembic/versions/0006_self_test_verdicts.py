"""0006 — the POST's verdicts: `model_self_tests` + `agents.self_test` (AIP-4).

Two pieces, one change:

- `model_self_tests` — the shared cache: one row per (provider row, model, suite version),
  so N agents on one model do not re-run the probes;
- `agents.self_test` — the agent's own copy of the last verdict it saw, with the failing
  probe's text (the row keeps the evidence, not only a boolean).

GUARDED both ways, because a database reaches this state by two roads: `create_all` on a
fresh install builds `model_self_tests` (a missing TABLE is created on every start) but
NEVER adds a column to an existing `agents` table — so the column arrives only through this
revision, and a database that already has either piece skips that piece here.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-25
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0006"
down_revision: Union[str, Sequence[str], None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLE = "model_self_tests"
_UNIQUE = "ix_model_self_tests_unique"
_PROVIDER_INDEX = "ix_model_self_tests_provider_id"


def _has_table() -> bool:
    return _TABLE in sa.inspect(op.get_bind()).get_table_names()


def _agent_columns() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    if "agents" not in inspector.get_table_names():
        return set()
    return {column["name"] for column in inspector.get_columns("agents")}


def upgrade() -> None:
    """Create the cache table and add the agent column — each only when missing."""
    if not _has_table():
        op.create_table(
            _TABLE,
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("provider_id", sa.Integer(), nullable=False),
            sa.Column("model_id", sa.String(length=200), nullable=False),
            sa.Column("suite", sa.String(length=40), nullable=False),
            sa.Column("passed", sa.Boolean(), nullable=False),
            sa.Column("probes", sa.JSON(), nullable=True),
            sa.Column("prompt_tokens", sa.Integer(), nullable=False),
            sa.Column("failing_probe", sa.Text(), nullable=True),
            sa.Column("error", sa.Text(), nullable=True),
            sa.Column(
                "tested_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("(CURRENT_TIMESTAMP)"),
                nullable=False,
            ),
            sa.ForeignKeyConstraint(["provider_id"], ["providers.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(_PROVIDER_INDEX, _TABLE, ["provider_id"], unique=False)
        op.create_index(_UNIQUE, _TABLE, ["provider_id", "model_id", "suite"], unique=True)

    if "agents" in sa.inspect(op.get_bind()).get_table_names() and "self_test" not in _agent_columns():
        op.add_column("agents", sa.Column("self_test", sa.JSON(), nullable=True))


def downgrade() -> None:
    """Drop the agent column and the cache table, each only when present."""
    if "self_test" in _agent_columns():
        op.drop_column("agents", "self_test")
    if _has_table():
        op.drop_index(_UNIQUE, table_name=_TABLE)
        op.drop_index(_PROVIDER_INDEX, table_name=_TABLE)
        op.drop_table(_TABLE)
