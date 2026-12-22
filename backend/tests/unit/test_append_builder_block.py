"""The context builder's system-prompt additions reach the LLM request.

`prepare_chat_context` / `build_llm_request` assemble the messages before the profile's
context builder runs; the `skill_aware` builder returns the same system prompt plus a
[Skills] block. `append_builder_block` merges that added suffix into the request.
"""

from app.api.v1.chat.context import append_builder_block


def _request(content: str = "SYSTEM") -> dict:
    return {"messages": [{"role": "system", "content": content}, {"role": "user", "content": "hi"}]}


def test_the_added_suffix_is_appended_to_the_system_message():
    kwargs = _request()
    append_builder_block(kwargs, "SYSTEM", "SYSTEM\n\n[Skills]\nnews-filing\n[/Skills]")
    assert kwargs["messages"][0]["content"] == "SYSTEM\n\n[Skills]\nnews-filing\n[/Skills]"
    assert kwargs["messages"][1]["content"] == "hi"


def test_an_unchanged_prompt_leaves_the_request_alone():
    kwargs = _request()
    append_builder_block(kwargs, "SYSTEM", "SYSTEM")
    assert kwargs["messages"][0]["content"] == "SYSTEM"


def test_a_prompt_that_is_not_the_same_base_is_ignored():
    kwargs = _request()
    append_builder_block(kwargs, "SYSTEM", "SOMETHING ELSE ENTIRELY")
    assert kwargs["messages"][0]["content"] == "SYSTEM"


def test_nothing_is_appended_without_a_leading_system_message():
    kwargs = {"messages": [{"role": "user", "content": "hi"}]}
    append_builder_block(kwargs, "SYSTEM", "SYSTEM\n\n[Skills]\nx")
    assert kwargs["messages"][0]["content"] == "hi"


def test_empty_builder_output_changes_nothing():
    kwargs = _request()
    append_builder_block(kwargs, "SYSTEM", "")
    assert kwargs["messages"][0]["content"] == "SYSTEM"
