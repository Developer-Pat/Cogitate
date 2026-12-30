"""Declared skills reach the prompt without a cognitive profile.

The [Skills] block is added by the skill-aware context builder, and the resolvers picked a
builder by Strategy Name only: `PipelineConfig` defaults to "default", a fresh install has
no cognitive profile, so an agent that DECLARES skills (a character package sets the row's
`skills`) ran the plain history-only builder and never loaded them.

The rule pinned here: an agent that declares skills gets the skill-aware builder in place of
the plain "default" — on both chat endpoints — while a profile that names another strategy
(minimal / augmented) keeps it; and the agent-chat descriptor carries the skills + folder
the builder reads.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.agent_chat.router import (
    _build_agent_descriptor,
    _resolve_agent_cognitive_config,
)
from app.api.v1.chat.router import _resolve_pipeline_config
from app.infrastructure.database.models import Agent, CognitiveProfile


async def _agent(
    session: AsyncSession,
    *,
    skills: list[str] | None = None,
    profile: CognitiveProfile | None = None,
) -> Agent:
    agent = Agent(
        name=f"zz-skills-agent-{uuid.uuid4().hex[:8]}",
        provider="deepseek",
        model="zz-model",
        skills=skills,
        cognitive_profile_id=profile.id if profile else None,
        workspace_key=None,
    )
    session.add(agent)
    await session.commit()
    await session.refresh(agent)
    return agent


async def _profile(session: AsyncSession, context_builder: str) -> CognitiveProfile:
    profile = CognitiveProfile(
        name=f"zz-skills-cog-{uuid.uuid4().hex[:8]}",
        context_builder=context_builder,
        executor="default",
        response_formatter="default",
    )
    session.add(profile)
    await session.commit()
    await session.refresh(profile)
    return profile


class TestAgentChatResolver:
    @pytest.mark.asyncio
    async def test_declared_skills_get_the_skill_aware_builder(self, test_session: AsyncSession):
        agent = await _agent(test_session, skills=["news-filing", "beat-buildout"])

        config = await _resolve_agent_cognitive_config(test_session, agent, None)

        assert config.context_builder == "skill_aware"

    @pytest.mark.asyncio
    async def test_no_declared_skills_keeps_the_plain_builder(self, test_session: AsyncSession):
        agent = await _agent(test_session, skills=None)

        config = await _resolve_agent_cognitive_config(test_session, agent, None)

        assert config.context_builder == "default"

    @pytest.mark.asyncio
    async def test_a_profile_naming_another_strategy_is_respected(
        self, test_session: AsyncSession
    ):
        profile = await _profile(test_session, "minimal")
        agent = await _agent(
            test_session, skills=["news-filing"], profile=profile
        )

        config = await _resolve_agent_cognitive_config(test_session, agent, None)

        assert config.context_builder == "minimal"

    @pytest.mark.asyncio
    async def test_a_skill_aware_profile_is_left_alone(self, test_session: AsyncSession):
        profile = await _profile(test_session, "skill_aware")
        agent = await _agent(test_session, skills=["news-filing"], profile=profile)

        config = await _resolve_agent_cognitive_config(test_session, agent, None)

        assert config.context_builder == "skill_aware"


class TestChatResolver:
    @pytest.mark.asyncio
    async def test_declared_skills_get_the_skill_aware_builder(self, test_session: AsyncSession):
        from types import SimpleNamespace

        agent = await _agent(test_session, skills=["news-filing"])

        context = SimpleNamespace(agent=agent)
        config = await _resolve_pipeline_config(test_session, context)  # type: ignore[arg-type]

        assert config.context_builder == "skill_aware"

    @pytest.mark.asyncio
    async def test_no_agent_and_no_skills_keep_the_plain_builder(self, test_session: AsyncSession):
        from types import SimpleNamespace

        agent = await _agent(test_session, skills=None)

        bare = await _resolve_pipeline_config(
            test_session, SimpleNamespace(agent=None)  # type: ignore[arg-type]
        )
        config = await _resolve_pipeline_config(
            test_session, SimpleNamespace(agent=agent)  # type: ignore[arg-type]
        )

        assert bare.context_builder == "default"
        assert config.context_builder == "default"


class TestDescriptorCarriesWhatTheBuilderReads:
    @pytest.mark.asyncio
    async def test_skill_and_folder_reach_the_agent_chat_descriptor(
        self, test_session: AsyncSession
    ):
        agent = await _agent(test_session, skills=["news-filing"])
        agent.workspace_key = "zz-skill-probe"
        await test_session.commit()

        desc = await _build_agent_descriptor(agent, None)

        assert desc.skills == ["news-filing"]
        assert desc.folder == "zz-skill-probe"
