"""The News Desk tool descriptors against the cogitate-news app's own OpenAPI.

The desk archive is a companion app (`cogitate-news`) whose wire contract is its
`/openapi.json`. The descriptors in `scripts.core.provision_news_desk` name the
endpoints Cogitate will call through the declarative (HTTP) tier — which POSTs a JSON
body. This file holds the two sides together:

- every descriptor endpoint is a path the app publishes, with a POST operation;
- every argument the descriptor declares is a body field the app accepts, and every
  field the app requires is required by the descriptor (so the LLM is told to send it).

The app is a running service (`COGITATE_NEWS_URL`, default http://127.0.0.1:8787).
When it is not reachable the tests SKIP: this is a contract check against the live
service, not a unit of the app.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import urlparse

import httpx
import pytest

# scripts/ is at the project root; the sweep runs pytest from backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))  # path-ok: locates the SOURCE tree to read source files; only DATA follows the installation root

from app.domain.tools.capabilities import GRAS, is_keyed, is_valid_capability, tier_for
from app.domain.tools.declarative import is_declarative
from scripts.core.provision_news_desk import NEWS_DESK_TOOLS

BASE_URL = (os.environ.get("COGITATE_NEWS_URL") or "http://127.0.0.1:8787").rstrip("/")


@pytest.fixture(scope="module")
def openapi() -> dict:
    try:
        response = httpx.get(f"{BASE_URL}/openapi.json", timeout=2.0)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        pytest.skip(f"cogitate-news is not reachable at {BASE_URL} ({exc.__class__.__name__})")
    return response.json()


def _resolve(openapi: dict, schema: dict) -> dict:
    ref = schema.get("$ref")
    if not ref:
        return schema
    return openapi["components"]["schemas"][ref.rsplit("/", 1)[-1]]


def _body_schema(openapi: dict, path: str) -> dict:
    operation = openapi["paths"][path]["post"]
    raw = operation["requestBody"]["content"]["application/json"]["schema"]
    return _resolve(openapi, raw)


def test_the_descriptors_are_declarative_gras_and_carry_a_capability():
    assert [tool["slug"] for tool in NEWS_DESK_TOOLS] == [
        "news_file",
        "news_read",
        "news_board",
        "news_subjects",
        "source_policy_file",
        "source_policy_lookup",
    ]
    for tool in NEWS_DESK_TOOLS:
        assert is_declarative("http")
        assert is_valid_capability(tool["capability"]), tool["slug"]
        assert tier_for(tool["capability"]) == GRAS, tool["slug"]
        assert not is_keyed(tool["capability"]), tool["slug"]
        assert tool["path"].startswith("/"), tool["slug"]
        schema = tool["arguments_schema"]
        assert schema["type"] == "object"
        assert set(schema["required"]) <= set(schema["properties"]), tool["slug"]


def test_every_endpoint_is_published_by_the_app_as_post(openapi: dict):
    for tool in NEWS_DESK_TOOLS:
        path = urlparse(tool["path"]).path
        assert path in openapi["paths"], f"{tool['slug']}: {path} is not in the app's OpenAPI"
        assert "post" in openapi["paths"][path], f"{path} has no POST operation"


def test_every_argument_is_a_body_field_and_app_required_fields_are_required(openapi: dict):
    for tool in NEWS_DESK_TOOLS:
        path = urlparse(tool["path"]).path
        body = _body_schema(openapi, path)
        app_properties = set(body.get("properties", {}))
        declared = tool["arguments_schema"]
        declared_properties = set(declared["properties"])
        missing = declared_properties - app_properties
        assert not missing, f"{tool['slug']}: the app does not accept {sorted(missing)} as body fields"
        app_required = set(body.get("required", []))
        assert app_required <= set(declared["required"]), (
            f"{tool['slug']}: the app requires {sorted(app_required)} — the descriptor "
            "must require them too"
        )
