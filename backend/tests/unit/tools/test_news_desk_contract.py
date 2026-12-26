"""The News Desk's tool descriptors against the cogitate-news app's own OpenAPI.

The desk archive is a companion app (`cogitate-news`) whose wire contract is its
`/openapi.json`, and whose wiring manifest — `desk.json`, served at `GET
/api/manifest` — names the six tool descriptors Cogitate installs through the
declarative (HTTP) tier, which POSTs a JSON body. This file holds the two sides
together:

- the live manifest passes the host's own validation and names the six tools;
- every descriptor endpoint is a path the app publishes, with a POST operation;
- every argument the descriptor declares is a body field the app accepts, and every
  field the app requires is required by the descriptor (so the LLM is told to send
  it).

The app is a running service (`COGITATE_NEWS_URL`, default http://127.0.0.1:8787).
When it is not reachable the tests SKIP: this is a contract check against the live
service, not a unit of the app.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
import pytest

# scripts/ is at the project root; the sweep runs pytest from backend/
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))  # path-ok: locates the SOURCE tree to read source files; only DATA follows the installation root

from app.domain.tools.capabilities import GRAS, is_keyed, is_valid_capability, tier_for
from app.domain.tools.declarative import is_declarative
from scripts.core.provision_app import validate_manifest

BASE_URL = (os.environ.get("COGITATE_NEWS_URL") or "http://127.0.0.1:8787").rstrip("/")

SIX_SLUGS = [
    "news_file",
    "news_read",
    "news_board",
    "news_subjects",
    "source_policy_file",
    "source_policy_lookup",
]


@pytest.fixture(scope="module")
def manifest() -> dict[str, Any]:
    try:
        response = httpx.get(f"{BASE_URL}/api/manifest", timeout=2.0)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        pytest.skip(f"cogitate-news is not reachable at {BASE_URL} ({exc.__class__.__name__})")
    payload: dict[str, Any] = response.json()
    return payload


@pytest.fixture(scope="module")
def openapi(manifest: dict[str, Any]) -> dict[str, Any]:
    response = httpx.get(f"{BASE_URL}/openapi.json", timeout=2.0)
    response.raise_for_status()
    document: dict[str, Any] = response.json()
    return document


def _resolve(openapi: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    ref = schema.get("$ref")
    if not ref:
        return schema
    resolved: dict[str, Any] = openapi["components"]["schemas"][ref.rsplit("/", 1)[-1]]
    return resolved


def _body_schema(openapi: dict[str, Any], path: str) -> dict[str, Any]:
    operation = openapi["paths"][path]["post"]
    raw = operation["requestBody"]["content"]["application/json"]["schema"]
    return _resolve(openapi, raw)


def test_the_live_manifest_passes_the_host_validation_and_names_six_tools(
    manifest: dict[str, Any],
) -> None:
    validate_manifest(manifest)
    assert manifest["format_version"] == "1.0"
    tools = manifest["tools"]
    assert [tool["slug"] for tool in tools] == SIX_SLUGS


def test_the_descriptors_are_declarative_gras_and_carry_a_capability(
    manifest: dict[str, Any],
) -> None:
    for tool in manifest["tools"]:
        assert is_declarative("http")
        assert is_valid_capability(tool["capability"]), tool["slug"]
        assert tier_for(tool["capability"]) == GRAS, tool["slug"]
        assert not is_keyed(tool["capability"]), tool["slug"]
        assert tool["method"] == "POST", tool["slug"]
        assert tool["path"].startswith("/"), tool["slug"]
        schema = tool["arguments_schema"]
        assert schema["type"] == "object"
        assert set(schema["required"]) <= set(schema["properties"]), tool["slug"]


def test_every_endpoint_is_published_by_the_app_as_post(
    manifest: dict[str, Any], openapi: dict[str, Any]
) -> None:
    for tool in manifest["tools"]:
        path = urlparse(tool["path"]).path
        assert path in openapi["paths"], f"{tool['slug']}: {path} is not in the app's OpenAPI"
        assert "post" in openapi["paths"][path], f"{path} has no POST operation"


def test_every_argument_is_a_body_field_and_app_required_fields_are_required(
    manifest: dict[str, Any], openapi: dict[str, Any]
) -> None:
    for tool in manifest["tools"]:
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
