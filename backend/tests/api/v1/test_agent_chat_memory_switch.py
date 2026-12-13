"""The deep-agent path's memory switch — carried by the resolver, honoured by the pipeline.

`agent_chat`'s `_resolve_agent_cognitive_config` read the profile's memory STRATEGY and stopped
there: the manager was the profile's, but the switch that makes it summarise was never set, so a
deep agent on a `kv_store` profile ran inert. The chat path's resolver carried the two fields.

These pin the resolver half (what the profile says, the config carries). The pipeline half — the
config actually reaching the manager, and a later turn switching it back off — is pinned in
`tests/unit/cognitive_pipeline/test_pipeline.py::TestTheSwitchTheConfigCarries`.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.agent_chat.router import _resolve_agent_cognitive_config
from app.infrastructure.database.models import Agent, CognitiveProfile, MemoryProfile


async def _profile(
    session: AsyncSession,
    *,
    strategy: str,
    compaction_threshold: int | None,
    summarization: bool,
) -> Agent:
    """A memory profile + a cognitive profile that points at it, of this test's own."""
    tag = uuid.uuid4().hex[:8]
    memory = MemoryProfile(
        name=f"zz-switch-mem-{tag}",
        strategy=strategy,
        window_size=50,
        persistence="sqlite" if strategy == "kv_store" else "memory",
        compaction_threshold=compaction_threshold,
        summarization=summarization,
    )
    session.add(memory)
    await session.flush()

    profile = CognitiveProfile(
        name=f"zz-switch-cog-{tag}",
        context_builder="default",
        executor="hybrid",
        response_formatter="default",
        memory_profile_id=memory.id,
    )
    session.add(profile)
    await session.flush()

    agent = Agent(
        name=f"zz-switch-agent-{tag}",
        provider="deepseek",
        model="zz-model",
        cognitive_profile_id=profile.id,
    )
    session.add(agent)
    await session.commit()
    return agent


class TestTheResolverCarriesTheSwitch:
    @pytest.mark.asyncio
    async def test_a_summarising_profile_carries_both_fields(self, test_session: AsyncSession):
        agent = await _profile(
            test_session,
            strategy="kv_store",
            compaction_threshold=5,
            summarization=True,
        )

        config = await _resolve_agent_cognitive_config(test_session, agent, None)

        assert config.memory_manager == "kv_store"
        assert config.summarization_enabled is True
        assert config.compaction_threshold == 5

    @pytest.mark.asyncio
    async def test_a_stateless_profile_carries_the_off_switch(self, test_session: AsyncSession):
        agent = await _profile(
            test_session,
            strategy="noop",
            compaction_threshold=None,
            summarization=False,
        )

        config = await _resolve_agent_cognitive_config(test_session, agent, None)

        assert config.memory_manager == "noop"
        assert config.summarization_enabled is False
        assert config.compaction_threshold is None

    @pytest.mark.asyncio
    async def test_an_agent_with_no_profile_defaults_to_off(self, test_session: AsyncSession):
        agent = Agent(
            name=f"zz-switch-bare-{uuid.uuid4().hex[:8]}",
            provider="deepseek",
            model="zz-model",
            cognitive_profile_id=None,
        )
        test_session.add(agent)
        await test_session.commit()

        config = await _resolve_agent_cognitive_config(test_session, agent, None)

        assert config.summarization_enabled is False
        assert config.compaction_threshold is None

    @pytest.mark.asyncio
    async def test_a_session_override_does_not_switch_it_off(self, test_session: AsyncSession):
        """A payload naming an executor must not silently disable summarisation."""
        agent = await _profile(
            test_session,
            strategy="kv_store",
            compaction_threshold=5,
            summarization=True,
        )

        config = await _resolve_agent_cognitive_config(
            test_session, agent, {"executor": "fast"}
        )

        assert config.executor == "fast"  # the override won where it spoke
        assert config.summarization_enabled is True  # and the switch survived it
        assert config.compaction_threshold == 5
