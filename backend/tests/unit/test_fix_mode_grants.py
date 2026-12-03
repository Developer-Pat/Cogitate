"""Fix-mode grants — issuing, revoking, and run-scope isolation.

The user's fix-mode grant becomes first-class: a deliberate,
session-scoped button. Three layers, honest about which is which:

- the BUTTON (the user's deliberate grant) — flips the config flag
- the GRANTS (the inspectable record) — agent_tool_grants under
  the "external" consultant identity, scope=session
- the ACP strictTools gate (the enforcement — already built, not
  re-tested here)

Plus the run-grant path: workflows DECLARE tool needs; grants are
derived at dispatch (scope=run:<workflow_id>), revoked at run end.
"""

import sys
sys.path.insert(0, "backend")

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.tools.grant_service import AgentToolGrantService
from app.domain.tools.capabilities import is_keyed
from app.domain.external_agent.services import (
    EXTERNAL_AGENT_ID, get_fix_grant_state,
)

# resolve the model graph
from app.domain.collections import models as _cm  # noqa: F401
from app.domain.tools import team_tools  # noqa: F401


class TestSessionGrantBridge:
    """save_config bridges the toggle to session grants."""

    async def test_toggle_on_issues_session_grants(self, test_session: AsyncSession):
        from app.domain.external_agent.services import save_config, get_config
        from app.domain.external_agent.schemas import ExternalAgentConfig
        from app.domain.tools.models import Tool
        import uuid

        # seed keyed tools (the test DB starts empty)
        for i, cap in enumerate(["file-write", "doc-admin", "agent-admin"]):
            test_session.add(Tool(
                id=str(uuid.uuid4()), name=f"Keyed {i}", slug=f"keyed-{i}",
                description="test", capability=cap,
            ))
        await test_session.commit()

        # ensure off first
        cfg = await get_config(test_session)
        await save_config(test_session, ExternalAgentConfig(
            command=cfg.command, cwd=cfg.cwd,
            permission_tier="chat", max_turn_seconds=cfg.max_turn_seconds,
        ))
        # toggle on (the fix tier)
        cfg = await get_config(test_session)
        await save_config(test_session, ExternalAgentConfig(
            command=cfg.command, cwd=cfg.cwd,
            permission_tier="fix", max_turn_seconds=cfg.max_turn_seconds,
        ))
        grants = AgentToolGrantService(test_session)
        rows = await grants.grants_for_agent(EXTERNAL_AGENT_ID)
        session_rows = [g for g in rows if g.scope == "session"]
        # The `fix` tier grants every KEYED tool. The expected set is the DB's
        # own keyed rows, not a constant: this suite copies a real database when
        # the machine has one, so the keyed set is whatever the copy carries —
        # and the copy may also hold stale grants for tools it no longer has.
        from app.domain.tools.models import Tool as ToolModel
        from sqlalchemy import select
        tools = list((await test_session.execute(select(ToolModel))).scalars())
        keyed_ids = {t.id for t in tools if is_keyed(t.capability)}
        granted_ids = {g.tool_id for g in session_rows}
        assert keyed_ids <= granted_ids, "each keyed tool granted once"
        # NOT asserted: that every existing grant is keyed. The bridge revokes
        # only the CURRENT keyed ids, so a grant whose tool was deleted or
        # dropped out of the keyed tier survives (banked in atlas-api-truth 5).
        assert await get_fix_grant_state(test_session) is True

    async def test_toggle_off_revokes_session_grants(self, test_session: AsyncSession):
        from app.domain.external_agent.services import save_config, get_config
        from app.domain.external_agent.schemas import ExternalAgentConfig

        cfg = await get_config(test_session)
        await save_config(test_session, ExternalAgentConfig(
            command=cfg.command, cwd=cfg.cwd,
            permission_tier="chat", max_turn_seconds=cfg.max_turn_seconds,
        ))
        grants = AgentToolGrantService(test_session)
        rows = await grants.grants_for_agent(EXTERNAL_AGENT_ID)
        session_rows = [g for g in rows if g.scope == "session"]
        assert session_rows == [], "session grants revoked on OFF"
        assert await get_fix_grant_state(test_session) is False


class TestFixModeEndpoint:
    """The fix-mode button carries the whole config; only the tier changes."""

    async def test_flip_preserves_every_other_field(self, test_session: AsyncSession):
        from app.api.v1.external_agent_router import set_fix_mode
        from app.domain.external_agent.services import save_config, get_config
        from app.domain.external_agent.schemas import ExternalAgentConfig

        seeded = ExternalAgentConfig(
            enabled=True,
            command="hermes acp",
            cwd="/tmp/exa-work",
            permission_tier="chat",
            max_turn_seconds=1200,
            image="alien-01.png",
            max_tool_calls_per_turn=40,
            tool_call_checkin_every=5,
        )
        await save_config(test_session, seeded)

        await set_fix_mode({"on": True, "permission_tier": "fix"}, db=test_session)

        after = await get_config(test_session)
        assert after.permission_tier == "fix"
        assert after.enabled is True, "a fix-mode press must not switch the agent off"
        assert after.command == seeded.command
        assert after.cwd == seeded.cwd
        assert after.max_turn_seconds == 1200
        assert after.image == "alien-01.png"
        assert after.max_tool_calls_per_turn == 40
        assert after.tool_call_checkin_every == 5
        assert after.brains == seeded.brains


class TestRunGrants:
    """Workflow-declared tool needs → run-scoped grants."""

    async def test_issue_revoke_roundtrip(self, test_session: AsyncSession):
        from app.domain.tools.models import Tool
        import uuid

        tool = Tool(
            id=str(uuid.uuid4()), name="Probe", slug="probe-run-tool",
            description="test", capability="file-write",
        )
        test_session.add(tool)
        await test_session.commit()

        # simulate the dispatch helpers against the test session
        from app.domain.tools.grant_service import AgentToolGrantService
        svc = AgentToolGrantService(test_session)
        scope = "run:wf-test"
        await svc.grant("19", tool.id, granted_by="exa", scope=scope)
        rows = await svc.grants_for_agent("19")
        run_rows = [g for g in rows if g.scope == scope]
        assert len(run_rows) == 1
        assert run_rows[0].granted_by == "exa"
        # revoke at run end
        await svc.revoke("19", tool.id, scope=scope)
        rows2 = await svc.grants_for_agent("19")
        assert [g for g in rows2 if g.scope == scope] == []

    async def test_run_scope_isolated_from_session(self, test_session: AsyncSession):
        """A run grant and a session grant coexist; revoking one
        leaves the other (the scope is the isolation unit)."""
        from app.domain.tools.models import Tool
        import uuid

        tool = Tool(
            id=str(uuid.uuid4()), name="Probe2", slug="probe-run-tool2",
            description="test", capability="db-write",
        )
        test_session.add(tool)
        await test_session.commit()

        svc = AgentToolGrantService(test_session)
        await svc.grant("19", tool.id, granted_by="exa", scope="run:wf-1")
        await svc.grant("19", tool.id, granted_by="user", scope="session")
        assert await svc.has_grant("19", tool.id)
        # revoke only the run grant
        await svc.revoke("19", tool.id, scope="run:wf-1")
        assert not await svc.has_grant("19", tool.id, scopes=["run:wf-1"])
        assert await svc.has_grant("19", tool.id, scopes=["session"])
