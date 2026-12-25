"""The POST (self-test) — the probe suite, the cache and the agent record (AIP-4).

What these defend:

- the tools suite asks four things of a model — emit a well-formed call, do NOT call when
  nothing is needed, read a tool result back, choose the ONE named tool among several — and
  a failure names the probe and keeps its own text;
- a single-tool kit skips the choice probe (not a failure); an agent with NO tools is an
  error, never a pass;
- the verdict is cached per (provider row, model, suite version), shared by agents on that
  model, and recorded on the agent row with the failing probe's text;
- a hard failure of the call itself is an error verdict, not a crash.
"""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy import delete, select

# scripts/ is at the project root; the sweep runs pytest from backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # path-ok: locates the SOURCE tree to read source files; only DATA follows the installation root

from app.domain.providers.model_self_test import (
    SUITE_TOOLS,
    ProbeAnswer,
    ToolCall,
    run_tool_suite,
    self_test_agent,
)
from app.infrastructure.database.models import Agent, ModelSelfTest, Provider


def _tool(name: str, description: str) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": {}},
        },
    }


SCHEMAS = [
    _tool("news_file", "File a headline on the news desk"),
    _tool("news_read", "Read a filed headline back"),
]


class FakeModel:
    """A scripted model: answers each probe from what the last message asks for."""

    def __init__(
        self,
        *,
        call: bool = True,
        spurious: bool = False,
        readback: bool = True,
        readback_empty: bool = False,
        right: bool = True,
    ) -> None:
        self.calls = 0
        self.call = call
        self.spurious = spurious
        self.readback = readback
        self.readback_empty = readback_empty
        self.right = right

    async def __call__(self, messages, tools):
        self.calls += 1
        content = str(messages[-1].get("content") or "")
        if "probe code" in content:
            if self.readback_empty:
                return ProbeAnswer(text="")
            text = "the probe code is acorn-42" if self.readback else "all done"
            return ProbeAnswer(text=text)
        if "named `" in content:
            name = "news_read" if self.right else "news_file"
            return ProbeAnswer(tool_calls=(ToolCall(name=name, arguments="{}", id="c2"),))
        if "two plus two" in content:
            if self.spurious:
                return ProbeAnswer(tool_calls=(ToolCall(name="news_file", arguments="{}", id="c1b"),))
            return ProbeAnswer(text="Four.")
        if not self.call:
            return ProbeAnswer(text="I do not need a tool for that.")
        return ProbeAnswer(
            tool_calls=(ToolCall(name="news_file", arguments='{"headline": "x"}', id="c1"),)
        )


# ---------------------------------------------------------------------------
# The probe suite
# ---------------------------------------------------------------------------


async def test_a_model_that_calls_reads_and_chooses_passes():
    outcome = await run_tool_suite(SCHEMAS, FakeModel())

    assert outcome.error == ""
    assert [p.name for p in outcome.probes] == [
        "call_emitted",
        "no_spurious_call",
        "call_to_answer",
        "right_tool",
    ]
    assert all(p.passed for p in outcome.probes)
    assert outcome.prompt_tokens > 0, "the tool-schema prompt cost is measured beside the probes"


async def test_a_text_only_model_fails_the_call_probe():
    outcome = await run_tool_suite(SCHEMAS, FakeModel(call=False))

    first = outcome.probes[0]
    assert first.passed is False and "answered in text" in first.detail
    readback = next(p for p in outcome.probes if p.name == "call_to_answer")
    assert readback.passed is False and "no tool call" in readback.detail


async def test_a_spurious_call_fails_the_restraint_probe():
    outcome = await run_tool_suite(SCHEMAS, FakeModel(spurious=True))

    probe = next(p for p in outcome.probes if p.name == "no_spurious_call")
    assert probe.passed is False and "no tool was needed" in probe.detail


async def test_ignoring_the_tool_result_fails_the_readback_probe():
    outcome = await run_tool_suite(SCHEMAS, FakeModel(readback=False))

    probe = next(p for p in outcome.probes if p.name == "call_to_answer")
    assert probe.passed is False and "acorn-42" in probe.detail


async def test_an_empty_answer_after_the_tool_result_is_named():
    outcome = await run_tool_suite(SCHEMAS, FakeModel(readback_empty=True))

    probe = next(p for p in outcome.probes if p.name == "call_to_answer")
    assert probe.passed is False and "answered nothing" in probe.detail


async def test_the_wrong_tool_fails_the_choice_probe():
    outcome = await run_tool_suite(SCHEMAS, FakeModel(right=False))

    probe = next(p for p in outcome.probes if p.name == "right_tool")
    assert probe.passed is False
    assert "called news_file" in probe.detail and "news_read" in probe.detail


async def test_a_single_tool_kit_skips_the_choice_probe():
    outcome = await run_tool_suite([SCHEMAS[0]], FakeModel())

    probe = next(p for p in outcome.probes if p.name == "right_tool")
    assert probe.skipped is True and probe.passed is True
    assert all(p.passed for p in outcome.probes)


async def test_no_tools_is_an_error_never_a_pass():
    outcome = await run_tool_suite([], FakeModel())

    assert outcome.probes == ()
    assert "no tools" in outcome.error


# ---------------------------------------------------------------------------
# The cache and the agent record
# ---------------------------------------------------------------------------


async def _bare(db) -> None:
    for model in (ModelSelfTest, Agent, Provider):
        await db.execute(delete(model))
    await db.commit()


def _provider(name: str = "deepseek", provider_type: str = "deepseek") -> Provider:
    return Provider(
        name=name,
        display_name=name,
        provider_type=provider_type,
        base_url="https://api.deepseek.com",
        is_active=True,
        config={},
    )


def _agent(name: str, key: str, *, model: str = "deepseek-flash") -> Agent:
    return Agent(
        name=name,
        provider="deepseek",
        model=model,
        workspace_key=key,
        is_active=True,
    )


async def _seed(db, *, name: str = "Bob", key: str = "bob", model: str = "deepseek-flash"):
    provider = _provider()
    db.add(provider)
    await db.flush()
    agent = _agent(name, key, model=model)
    db.add(agent)
    await db.commit()
    return provider, agent


async def test_the_verdict_is_cached_per_model_and_recorded_on_the_agent(test_session):
    await _bare(test_session)
    provider, agent = await _seed(test_session)
    fake = FakeModel()

    verdict = await self_test_agent(test_session, "bob", schemas=SCHEMAS, complete=fake)

    assert verdict.passed is True and verdict.cached is False
    assert verdict.provider == "deepseek" and verdict.model == "deepseek-flash"
    assert verdict.suite == SUITE_TOOLS and verdict.prompt_tokens > 0

    row = (
        await test_session.execute(
            select(ModelSelfTest).where(ModelSelfTest.provider_id == provider.id)
        )
    ).scalars().one()
    assert (row.model_id, row.suite, row.passed) == ("deepseek-flash", SUITE_TOOLS, True)
    assert [p["name"] for p in row.probes] == [p.name for p in verdict.probes]

    await test_session.refresh(agent)
    assert agent.self_test is not None
    assert agent.self_test["passed"] is True
    assert agent.self_test["suite"] == SUITE_TOOLS
    assert agent.self_test["provider"] == "deepseek"

    again = FakeModel()
    cached = await self_test_agent(test_session, "bob", schemas=SCHEMAS, complete=again)
    assert cached.passed is True and cached.cached is True
    assert again.calls == 0, "a cached verdict is served without another provider call"

    fresh = FakeModel()
    rerun = await self_test_agent(
        test_session, "bob", fresh=True, schemas=SCHEMAS, complete=fresh
    )
    assert rerun.cached is False and fresh.calls == 4


async def test_a_failing_verdict_keeps_the_failing_probes_text_on_the_agent(test_session):
    await _bare(test_session)
    _provider_row, agent = await _seed(test_session)

    verdict = await self_test_agent(
        test_session, "bob", schemas=SCHEMAS, complete=FakeModel(call=False)
    )

    assert verdict.passed is False and verdict.status == "failed"
    assert verdict.failing_probe.startswith("call_emitted —")
    await test_session.refresh(agent)
    assert agent.self_test is not None
    assert agent.self_test["passed"] is False
    assert "call_emitted" in (agent.self_test["failing_probe"] or "")


async def test_two_agents_on_one_model_share_the_cache(test_session):
    await _bare(test_session)
    provider = _provider()
    test_session.add(provider)
    await test_session.flush()
    test_session.add_all(
        [
            _agent("Bob", "bob"),
            _agent("Lois", "lois"),
        ]
    )
    await test_session.commit()

    first = FakeModel()
    assert (await self_test_agent(test_session, "bob", schemas=SCHEMAS, complete=first)).passed
    second = FakeModel()
    verdict = await self_test_agent(test_session, "lois", schemas=SCHEMAS, complete=second)
    assert verdict.cached is True and second.calls == 0
    assert (await test_session.execute(select(ModelSelfTest))).scalars().all()[0].passed is True


async def test_an_unknown_agent_key_is_a_stated_error(test_session):
    await _bare(test_session)

    verdict = await self_test_agent(test_session, "nobody", schemas=SCHEMAS, complete=FakeModel())

    assert verdict.passed is False and verdict.status == "error"
    assert "no agent with key" in verdict.error


async def test_a_missing_provider_row_is_a_stated_error(test_session):
    await _bare(test_session)
    test_session.add(_agent("Bob", "bob"))
    await test_session.commit()

    verdict = await self_test_agent(test_session, "bob", schemas=SCHEMAS, complete=FakeModel())

    assert verdict.status == "error" and "no provider row named" in verdict.error


async def test_a_broken_call_is_an_error_verdict_and_still_recorded(test_session):
    await _bare(test_session)
    _provider_row, agent = await _seed(test_session)

    async def broken(messages, tools):
        raise RuntimeError("connection refused")

    verdict = await self_test_agent(test_session, "bob", schemas=SCHEMAS, complete=broken)

    assert verdict.passed is False and verdict.status == "error"
    assert "RuntimeError" in verdict.error and "connection refused" in verdict.error
    await test_session.refresh(agent)
    assert agent.self_test is not None and "connection refused" in agent.self_test["error"]


def test_the_cli_parses_self_test():
    from scripts.core.install_agent import build_parser

    args = build_parser().parse_args(["self-test", "bob", "--fresh"])

    assert args.command == "self-test"
    assert args.key == "bob" and args.fresh is True
