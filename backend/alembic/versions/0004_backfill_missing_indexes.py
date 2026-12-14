"""0004 — backfill the thirteen indexes the live database never received.

`create_all` builds missing TABLES and never adds an index to a table that
already exists. These thirteen indexes were added to the models after the live
database's tables were first built, so they never reached it: `usage_logs` and
`chat_messages` carried no index at all, `agents` was missing four and
`chat_sessions` one. Measured 2026-12-14 against a fresh `create_all` build: 13
model-declared indexes absent outright. (A further 27 are absent by NAME only —
the same column tuple sits under a legacy `idx_*` name or a SQLite autoindex —
and are deliberately not touched here.)

GUARDED per index: every fresh install is built by `create_all` and already
carries them, and a database built by the migration chain got them from `0001`.
The upgrade skips an index whose name is already present rather than failing on
it; it only creates what is missing.

The downgrade is a NO-OP. These thirteen are part of the chain's own 0003 shape
(`0001` creates them), so dropping them here would break `0001`'s downgrade with
`no such index`. On a legacy database the pre-0004 state — missing indexes — is
the defect this revision repairs, not a shape worth restoring.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-14
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0004"
down_revision: Union[str, Sequence[str], None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (table, index name, columns) — the model's own naming (`ix_<table>_<column>`).
_MISSING_INDEXES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("agents", "ix_agents_cognitive_profile_id", ("cognitive_profile_id",)),
    ("agents", "ix_agents_kit_id", ("kit_id",)),
    ("agents", "ix_agents_package_id", ("package_id",)),
    ("agents", "ix_agents_workspace_key", ("workspace_key",)),
    ("chat_messages", "ix_chat_messages_created_at", ("created_at",)),
    ("chat_messages", "ix_chat_messages_role", ("role",)),
    ("chat_messages", "ix_chat_messages_session_id", ("session_id",)),
    ("chat_sessions", "ix_chat_sessions_is_active", ("is_active",)),
    ("usage_logs", "ix_usage_logs_agent_id", ("agent_id",)),
    ("usage_logs", "ix_usage_logs_created_at", ("created_at",)),
    ("usage_logs", "ix_usage_logs_model", ("model",)),
    ("usage_logs", "ix_usage_logs_provider", ("provider",)),
    ("usage_logs", "ix_usage_logs_session_id", ("session_id",)),
)


def upgrade() -> None:
    """Create each missing index — unless its table or the index itself is already there."""
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    existing_by_table: dict[str, set[str]] = {}
    for table, name, columns in _MISSING_INDEXES:
        if table not in tables:
            continue
        if table not in existing_by_table:
            existing_by_table[table] = {
                index["name"] for index in inspector.get_indexes(table)
            }
        if name in existing_by_table[table]:
            continue
        op.create_index(op.f(name), table, list(columns), unique=False)
        existing_by_table[table].add(name)


def downgrade() -> None:
    """No-op: `0001` owns these thirteen indexes and its own downgrade drops them."""
    return
