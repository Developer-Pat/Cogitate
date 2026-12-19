"""The provider-facing tool schemas — app-internal metadata never leaves the app.

The internal tool lists carry ``x-cogitate-tool`` (id/icon/color/category) beside the OpenAI
shape. A strict provider validator refuses the unknown key: Mistral 5 via OpenRouter answered
422 ``extra_forbidden`` on every tool and the chat turn failed before any text streamed. The
workflow node already stripped it before binding tools; the chat request builders must too.
"""
from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

from app.domain.tools.llm_schema import provider_tool_schemas


def _internal_tool(name: str = "datetime"):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": "Get current date/time and perform date operations",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
        "x-cogitate-tool": {"id": None, "icon": None, "color": None, "category": None},
    }


def test_provider_tool_schemas_strips_the_internal_metadata() -> None:
    clean = provider_tool_schemas([_internal_tool()])

    assert clean == [
        {
            "type": "function",
            "function": _internal_tool()["function"],
        }
    ]
    assert "x-cogitate-tool" not in clean[0]


def test_provider_tool_schemas_leaves_a_clean_definition_alone() -> None:
    tool = {"type": "function", "function": {"name": "x", "description": "", "parameters": {}}}

    assert provider_tool_schemas([tool]) == [tool]


def test_the_chat_request_carries_no_internal_metadata() -> None:
    """build_llm_request is the boundary: what it puts in tools=[...] is what the provider sees."""
    from app.api.v1.chat.context import build_llm_request

    context = SimpleNamespace(
        model="openrouter/mistralai/mistral-5-nano",
        messages=[{"role": "user", "content": "hi"}],
        input_budget=None,
        api_base=None,
        api_key=None,
        provider_type="openrouter",
        llm_tools=[_internal_tool()],
        request_params={},
    )

    request = build_llm_request(cast(Any, context), stream=True)

    assert request["tools"] == [{"type": "function", "function": _internal_tool()["function"]}]
    assert all("x-cogitate-tool" not in entry for entry in request["tools"])
    assert request["tool_choice"] == "auto"
