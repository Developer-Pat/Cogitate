"""Provision an application's wiring from its manifest — tools, kit and macro topics.

A companion application declares its wiring in a manifest (`desk.json`, served at
`GET /api/manifest`): the tool descriptors Cogitate installs as declarative HTTP tool
rows, the kit that grants them, and the macro topics the application supplies. This
script reads a manifest from a URL or a file and installs it, idempotently:

- the tool rows — type `http`, method POST, endpoint = base URL + `path` — upserted
  by slug;
- the kit (a tool-typed collection) with the tools as members AND granted to the kit
  in `tool_collection_permissions` (a kit that only lists members grants nothing —
  the surface reads the permission rows), plus any shipped tools the manifest names
  in `kit.builtin_tools`;
- the macro topics — each entry becomes one meta topic with its sub-topic sets mapped
  A1.. in order (create-if-missing: a re-run never overwrites the user's edits);
- the team — an optional `team` block names an agent-typed collection (find-or-create by
  name; the resolved `--agents` become its members);
- the kit on the agents named in `--agents` (agent name or workspace key).

It knows no application by name: every name, path and prompt comes from the manifest.

Usage:
    uv run python scripts/core/provision_app.py --app http://127.0.0.1:8787 --agents bob,reporter-probe
    uv run python scripts/core/provision_app.py --manifest path/to/desk.json --base-url http://127.0.0.1:8787
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import uuid
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.agent_kits.service import AgentKitService
from app.domain.collections.models import Collection, CollectionItem
from app.domain.tools.capabilities import GRAS, is_keyed, is_valid_capability, tier_for
from app.domain.tools.models import Tool
from app.domain.tools.tool_permission_models import ToolCollectionPermission
from app.infrastructure.database.models import Agent, MacroSet, MetaTopic

MANIFEST_FORMAT_VERSION = "1.0"
DEFAULT_TOOL_TIMEOUT_MS = 30_000
SLUG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]*$")


class ManifestError(ValueError):
    """A manifest the host refuses — validated before anything is written."""


DESK_SKILLS_FILE = ".desk-skills.json"


def _require_text(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ManifestError(f"{where} must be a non-empty string")
    return value


def validate_manifest(manifest: Any) -> None:
    """Refuse a manifest the host cannot install; raise ManifestError with the reason."""
    if not isinstance(manifest, dict):
        raise ManifestError("the manifest must be a JSON object")
    version = manifest.get("format_version")
    if version != MANIFEST_FORMAT_VERSION:
        raise ManifestError(
            f"format_version {version!r} is not supported (this host reads "
            f"{MANIFEST_FORMAT_VERSION!r})"
        )

    kit = manifest.get("kit")
    if not isinstance(kit, dict):
        raise ManifestError("the manifest must carry a kit (`kit`)")
    _require_text(kit.get("name"), "kit.name")
    builtin = kit.get("builtin_tools", [])
    if not isinstance(builtin, list) or not all(
        isinstance(slug, str) and slug.strip() for slug in builtin
    ):
        raise ManifestError("kit.builtin_tools must be a list of tool slugs")

    tools = manifest.get("tools")
    if not isinstance(tools, list) or not tools:
        raise ManifestError("the manifest must carry at least one tool (`tools`)")
    seen: set[str] = set()
    for index, tool in enumerate(tools):
        where = f"tools[{index}]"
        if not isinstance(tool, dict):
            raise ManifestError(f"{where} must be an object")
        slug = _require_text(tool.get("slug"), f"{where}.slug")
        if not SLUG_PATTERN.match(slug):
            raise ManifestError(f"{where}.slug {slug!r} is not a lowercase slug")
        if slug in seen:
            raise ManifestError(f"{where}.slug {slug!r} is declared twice")
        seen.add(slug)
        _require_text(tool.get("name"), f"{where}.name")
        _require_text(tool.get("description"), f"{where}.description")
        capability = tool.get("capability")
        if not is_valid_capability(capability):
            raise ManifestError(
                f"{where}.capability {capability!r} is not a known capability"
            )
        if is_keyed(capability) or tier_for(capability) != GRAS:
            raise ManifestError(
                f"{where}.capability {capability!r} is keyed — an installed tool may "
                "not reach the keyed tier (the declarative trust rule)"
            )
        method = str(tool.get("method", "POST")).upper()
        if method != "POST":
            raise ManifestError(
                f"{where}.method {method!r} is not supported — the declarative tier "
                "POSTs a JSON body"
            )
        path = _require_text(tool.get("path"), f"{where}.path")
        if not path.startswith("/"):
            raise ManifestError(f"{where}.path {path!r} must start with '/'")
        tags = tool.get("tags", [])
        if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
            raise ManifestError(f"{where}.tags must be a list of strings")
        schema = tool.get("arguments_schema")
        if not isinstance(schema, dict) or schema.get("type") != "object":
            raise ManifestError(f"{where}.arguments_schema must be an object schema")
        properties = schema.get("properties")
        if not isinstance(properties, dict):
            raise ManifestError(f"{where}.arguments_schema needs `properties`")
        required = schema.get("required", [])
        if not isinstance(required, list) or not set(required) <= set(properties):
            raise ManifestError(
                f"{where}.arguments_schema `required` must name declared properties"
            )
        timeout = tool.get("timeout_ms", DEFAULT_TOOL_TIMEOUT_MS)
        if not isinstance(timeout, int) or isinstance(timeout, bool) or timeout <= 0:
            raise ManifestError(f"{where}.timeout_ms must be a positive integer")

    topics = manifest.get("macro_topics", [])
    if not isinstance(topics, list):
        raise ManifestError("macro_topics must be a list")
    for index, topic in enumerate(topics):
        where = f"macro_topics[{index}]"
        if not isinstance(topic, dict):
            raise ManifestError(f"{where} must be an object")
        _require_text(topic.get("name"), f"{where}.name")
        _require_text(topic.get("description"), f"{where}.description")
        _require_text(topic.get("namespace", "agent"), f"{where}.namespace")
        subtopics = topic.get("subtopics")
        if not isinstance(subtopics, list) or not subtopics:
            raise ManifestError(f"{where}.subtopics must be a non-empty list")
        for sub_index, subtopic in enumerate(subtopics):
            sub_where = f"{where}.subtopics[{sub_index}]"
            if not isinstance(subtopic, dict):
                raise ManifestError(f"{sub_where} must be an object")
            _require_text(subtopic.get("topic"), f"{sub_where}.topic")
            _require_text(subtopic.get("name"), f"{sub_where}.name")
            _require_text(subtopic.get("description"), f"{sub_where}.description")
            prompts = subtopic.get("prompts")
            if not isinstance(prompts, list) or not 1 <= len(prompts) <= 5:
                raise ManifestError(
                    f"{sub_where}.prompts must be a list of 1..5 prompts"
                )
            if not all(isinstance(prompt, str) and prompt.strip() for prompt in prompts):
                raise ManifestError(f"{sub_where}.prompts must be non-empty strings")

    skills = manifest.get("skills", [])
    if not isinstance(skills, list):
        raise ManifestError("skills must be a list of skill names")
    seen_skills: set[str] = set()
    for index, name in enumerate(skills):
        where = f"skills[{index}]"
        if not isinstance(name, str) or not SLUG_PATTERN.match(name):
            raise ManifestError(f"{where} must be a lowercase skill name (a-z0-9._-)")
        if name in seen_skills:
            raise ManifestError(f"{where} {name!r} is declared twice")
        seen_skills.add(name)

    team = manifest.get("team")
    if team is not None:
        if not isinstance(team, dict):
            raise ManifestError("team must be an object")
        _require_text(team.get("name"), "team.name")
        for field in ("icon", "description", "color"):
            value = team.get(field)
            if value is not None and not isinstance(value, str):
                raise ManifestError(f"team.{field} must be a string")


def service_base_url(
    manifest: dict[str, Any],
    *,
    explicit: str | None = None,
    manifest_url: str | None = None,
    environ: Mapping[str, str] | None = None,
) -> str:
    """The base URL the tool endpoints are built on, in precedence order.

    explicit (`--base-url`) -> the origin the manifest was fetched from -> the env
    var the manifest names (`service.base_url_env`) -> `service.base_url` ->
    `http://127.0.0.1:<service.default_port>`.
    """
    env = os.environ if environ is None else environ
    if explicit:
        return explicit.rstrip("/")
    if manifest_url:
        parsed = urlparse(manifest_url)
        return f"{parsed.scheme}://{parsed.netloc}"
    service = manifest.get("service") or {}
    env_name = service.get("base_url_env")
    if isinstance(env_name, str) and env.get(env_name):
        return env[env_name].rstrip("/")
    declared = service.get("base_url")
    if isinstance(declared, str) and declared.strip():
        return declared.rstrip("/")
    port = service.get("default_port")
    if not isinstance(port, int) or isinstance(port, bool):
        raise ManifestError(
            "no base URL: pass --base-url, or have the manifest name "
            "service.default_port or service.base_url_env"
        )
    return f"http://127.0.0.1:{port}"


def load_manifest(source: str) -> tuple[dict[str, Any], str | None]:
    """Read a manifest from an http(s) URL or a local file path.

    Returns the manifest and, when it was fetched over HTTP, its URL.
    """
    url: str | None
    if source.startswith(("http://", "https://")):
        response = httpx.get(source, timeout=10.0)
        response.raise_for_status()
        payload = response.json()
        url = source
    else:
        payload = json.loads(Path(source).read_text(encoding="utf-8"))
        url = None
    if not isinstance(payload, dict):
        raise ManifestError(f"the manifest at {source} is not a JSON object")
    return payload, url


def _stored_entity_id(tool_id: str) -> str:
    """The form `tools.id` is stored in: 32 hex characters, no dashes."""
    return str(tool_id).replace("-", "")


def fetch_skills(base_url: str, names: list[str]) -> dict[str, str]:
    """Fetch each declared skill's markdown from the application's `/api/skills/<name>`."""
    texts: dict[str, str] = {}
    with httpx.Client(timeout=10.0) as client:
        for name in names:
            url = f"{base_url}/api/skills/{name}"
            response = client.get(url)
            if response.status_code != 200:
                raise ManifestError(
                    f"skill {name!r}: the application answered HTTP "
                    f"{response.status_code} at {url}"
                )
            texts[name] = response.text
    return texts


def _read_desk_skills_record(path: Path) -> list[str]:
    """The desk-owned skill names recorded for one agent (empty when none)."""
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    names = data.get("skills") if isinstance(data, dict) else None
    return [str(name) for name in names] if isinstance(names, list) else []


def _install_skills(agent: Agent, names: list[str], texts: Mapping[str, str]) -> dict[str, Any]:
    """Write the manifest's skills into ONE agent's workspace — DESK-OWNED files.

    Files land at `agents/<key>/skills/<name>.skill.md` and the names join the
    agent's `skills` list (the derived agent.json refreshes with the row). The
    desk-owned set is recorded in `skills/.desk-skills.json`: a re-run refreshes
    changed text and removes a skill the manifest no longer lists — never a
    package-owned or grown skill, which is not in the record.
    """
    from app.domain.agents import workspace as ws

    key = agent.workspace_key or ""
    if not key:
        return {"agent": agent.name, "written": [], "removed": [], "skipped": "no workspace_key"}
    root = ws.AGENTS_ROOT / key
    skills_dir = root / "skills"
    skills_dir.mkdir(parents=True, exist_ok=True)
    record_path = skills_dir / DESK_SKILLS_FILE
    owned = _read_desk_skills_record(record_path)

    written: list[str] = []
    removed: list[str] = []
    for name in names:
        target = skills_dir / f"{name}.skill.md"
        text = texts[name]
        if not target.is_file() or target.read_text(encoding="utf-8") != text:
            target.write_text(text, encoding="utf-8")
            written.append(name)
    for old in owned:
        if old in names:
            continue
        stale = skills_dir / f"{old}.skill.md"
        if stale.is_file():
            stale.unlink()
        removed.append(old)

    current = list(agent.skills or [])
    changed = False
    for name in names:
        if name not in current:
            current.append(name)
            changed = True
    for old in removed:
        if old in current:
            current.remove(old)
            changed = True
    if changed:
        agent.skills = current

    record_path.write_text(json.dumps({"skills": names}, indent=2) + "\n", encoding="utf-8")

    # the derived agent.json is a snapshot of the row — refresh one that exists
    agent_json_path = root / "agent.json"
    if agent_json_path.is_file():
        agent_json_path.write_text(json.dumps(ws.agent_json(agent), indent=2), encoding="utf-8")

    return {"agent": f"{agent.name} ({agent.id})", "written": written, "removed": removed}


async def _ensure_tool(db: AsyncSession, spec: dict[str, Any], base_url: str) -> Tool:
    tool = (
        await db.execute(select(Tool).where(Tool.slug == spec["slug"]))
    ).scalars().first()
    fields = {
        "name": spec["name"],
        "description": spec["description"],
        "type": "http",
        "endpoint": base_url + spec["path"],
        "arguments_schema": spec["arguments_schema"],
        "capability": spec["capability"],
        "timeout_ms": spec.get("timeout_ms", DEFAULT_TOOL_TIMEOUT_MS),
        "requires_auth": False,
        "tags": spec.get("tags", []),
        "is_active": True,
    }
    if tool is None:
        tool = Tool(
            id=uuid.uuid4().hex,
            slug=spec["slug"],
            version="1.0.0",
            is_builtin=False,
            config_schema={},
            **fields,
        )
        db.add(tool)
    else:
        for key, value in fields.items():
            setattr(tool, key, value)
    await db.flush()
    return tool


async def _ensure_kit(db: AsyncSession, spec: dict[str, Any]) -> Collection:
    kit = (
        await db.execute(
            select(Collection).where(
                Collection.name == spec["name"], Collection.entity_type == "tool"
            )
        )
    ).scalars().first()
    description = spec.get("description", "")
    if kit is None:
        kit = Collection(
            id=str(uuid.uuid4()),
            user_key="default",
            name=spec["name"],
            description=description,
            entity_type="tool",
        )
        db.add(kit)
        await db.flush()
    elif description and kit.description != description:
        kit.description = description
        await db.flush()
    return kit


async def _ensure_member_and_grant(db: AsyncSession, kit: Collection, tool: Tool) -> bool:
    """The kit's member row AND its grant. Returns True when either was created."""
    created = False
    stored_id = _stored_entity_id(tool.id)
    item = (
        await db.execute(
            select(CollectionItem).where(
                CollectionItem.collection_id == kit.id,
                CollectionItem.entity_type == "tool",
                CollectionItem.entity_id == stored_id,
            )
        )
    ).scalars().first()
    if item is None:
        db.add(
            CollectionItem(
                id=str(uuid.uuid4()),
                collection_id=kit.id,
                entity_id=stored_id,
                entity_type="tool",
                entity_name=tool.name,
            )
        )
        created = True
    perm = (
        await db.execute(
            select(ToolCollectionPermission).where(
                ToolCollectionPermission.collection_id == kit.id,
                ToolCollectionPermission.tool_id == stored_id,
            )
        )
    ).scalars().first()
    if perm is None:
        db.add(
            ToolCollectionPermission(
                id=uuid.uuid4().hex,
                tool_id=stored_id,
                collection_id=kit.id,
                permission_level="execute",
            )
        )
        created = True
    if created:
        await db.flush()
    return created


async def _resolve_agent(db: AsyncSession, key: str) -> Agent | None:
    needle = key.strip().lower()
    if not needle:
        return None
    return (
        await db.execute(
            select(Agent).where(
                (func.lower(Agent.workspace_key) == needle)
                | (func.lower(Agent.name) == needle)
            )
        )
    ).scalars().first()


async def _ensure_team(
    db: AsyncSession, spec: dict[str, Any], agents: list[Agent]
) -> dict[str, Any]:
    """Find-or-create the agent-typed team collection and add the resolved agents.

    The team is a collection (`entity_type='agent'`) found by NAME; an existing one is
    kept and only refreshed where the manifest declares a value that differs (the kit's
    rule). Each agent is added once — a member row per (collection, agent); a re-run adds
    nothing.
    """
    team = (
        await db.execute(
            select(Collection).where(
                Collection.name == spec["name"], Collection.entity_type == "agent"
            )
        )
    ).scalars().first()
    created = False
    if team is None:
        team = Collection(
            id=str(uuid.uuid4()),
            user_key="default",
            name=spec["name"],
            description=spec.get("description", "") or "",
            entity_type="agent",
            icon=spec.get("icon") or "folder",
            color=spec.get("color") or "#3B82F6",
        )
        db.add(team)
        await db.flush()
        created = True
    else:
        changed = False
        for field in ("description", "icon", "color"):
            value = spec.get(field)
            if value and getattr(team, field) != value:
                setattr(team, field, value)
                changed = True
        if changed:
            await db.flush()

    added: list[str] = []
    present: list[str] = []
    for agent in agents:
        entity_id = str(agent.id)
        item = (
            await db.execute(
                select(CollectionItem).where(
                    CollectionItem.collection_id == team.id,
                    CollectionItem.entity_type == "agent",
                    CollectionItem.entity_id == entity_id,
                )
            )
        ).scalars().first()
        if item is not None:
            present.append(agent.name)
            continue
        db.add(
            CollectionItem(
                id=str(uuid.uuid4()),
                collection_id=team.id,
                entity_id=entity_id,
                entity_type="agent",
                entity_name=agent.name,
            )
        )
        added.append(agent.name)
    if added:
        await db.flush()
    return {
        "name": team.name,
        "id": team.id,
        "created": created,
        "added": added,
        "present": present,
    }


async def _ensure_builtin_grant(
    db: AsyncSession, kit: Collection, slug: str
) -> tuple[bool, bool]:
    """Grant a BUILTIN tool to the kit. Returns (found, created).

    A builtin's tool row is written by the app's startup sync (auto_sync_tools), not
    by this script — `found=False` means the app has not synced the registry yet.
    """
    tool = (
        await db.execute(select(Tool).where(Tool.slug == slug))
    ).scalars().first()
    if tool is None:
        return False, False
    created = await _ensure_member_and_grant(db, kit, tool)
    return True, created


def _json_mappings(raw: Any) -> list[dict[str, Any]]:
    """The meta topic's topic_mappings as a list (a bad/empty value → [])."""
    try:
        parsed = json.loads(raw) if raw else []
    except (TypeError, ValueError):
        return []
    return [e for e in parsed if isinstance(e, dict)] if isinstance(parsed, list) else []


def _next_slot(mappings: list[dict[str, Any]]) -> tuple[str, int]:
    """The next free key slot on a meta topic's own bank — one past the last entry.

    The prefix comes from the mappings themselves (A1..A5, M1..M5); a topic with
    no mapping yet starts at A1.
    """
    prefix, highest = "A", 0
    for entry in mappings:
        slot = str(entry.get("slot_start") or "")
        match = re.match(r"^([A-Za-z]+)(\d+)$", slot)
        if match:
            prefix = match.group(1)
            highest = max(highest, int(match.group(2)))
    return prefix, highest + 1


async def _ensure_macro_topic(db: AsyncSession, spec: dict[str, Any]) -> dict[str, Any]:
    """Install one manifest macro topic and its sub-topic sets. Create-if-missing."""
    subtopics = spec["subtopics"]
    mappings = json.dumps(
        [
            {"topic": subtopic["topic"], "slot_start": f"A{index + 1}"}
            for index, subtopic in enumerate(subtopics)
        ]
    )
    namespace = spec.get("namespace", "agent")
    meta = (
        await db.execute(
            select(MetaTopic).where(
                MetaTopic.user_key == "default",
                MetaTopic.name == spec["name"],
            )
        )
    ).scalars().first()
    meta_created = False
    meta_updated: list[str] = []
    if meta is None:
        meta = MetaTopic(
            user_key="default",
            namespace=namespace,
            name=spec["name"],
            description=spec["description"],
            topic_mappings=mappings,
            is_active=True,
        )
        db.add(meta)
        await db.flush()
        meta_created = True
    else:
        # A MANIFEST THAT GAINS A SUB-TOPIC REACHES THE KEYS (2026-12-28): the
        # mapping was written once, at creation — a sub-topic added later got its
        # set created but no key slot. Merge the missing topics in after the last
        # slot; keep every existing mapping as it is (the user may have moved a set).
        existing_mappings = _json_mappings(meta.topic_mappings)
        mapped = {e.get("topic") for e in existing_mappings if isinstance(e, dict)}
        for subtopic in subtopics:
            if subtopic["topic"] in mapped:
                continue
            prefix, number = _next_slot(existing_mappings)
            existing_mappings.append(
                {"topic": subtopic["topic"], "slot_start": f"{prefix}{number}"}
            )
            mapped.add(subtopic["topic"])
            meta_updated.append(subtopic["topic"])
        if meta_updated:
            meta.topic_mappings = json.dumps(existing_mappings)
        if spec.get("description") and meta.description != spec["description"]:
            meta.description = spec["description"]
            if not meta_updated:
                meta_updated.append("<description>")
        await db.flush()

    created: list[str] = []
    present: list[str] = []
    for index, subtopic in enumerate(subtopics):
        existing = (
            await db.execute(
                select(MacroSet).where(
                    MacroSet.user_key == "default",
                    MacroSet.topic == subtopic["topic"],
                    MacroSet.name == subtopic["name"],
                )
            )
        ).scalars().first()
        if existing is not None:
            present.append(subtopic["topic"])
            continue
        prompts = subtopic["prompts"]
        slots: list[str | None] = prompts + [None] * (5 - len(prompts))
        db.add(
            MacroSet(
                user_key="default",
                namespace=namespace,
                topic=subtopic["topic"],
                name=subtopic["name"],
                description=subtopic["description"],
                is_active=True,
                sort_order=index,
                **{f"f{i + 1}_macro": prompt for i, prompt in enumerate(slots)},
            )
        )
        await db.flush()
        created.append(subtopic["topic"])

    return {
        "meta_topic": spec["name"],
        "meta_topic_created": meta_created,
        "meta_topic_updated": meta_updated,
        "sets_created": created,
        "sets_present": present,
    }


async def provision_manifest(
    db: AsyncSession,
    manifest: dict[str, Any],
    *,
    base_url: str,
    agents: list[str] | None = None,
    skill_texts: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Install a manifest's wiring — tools, kit, macro topics, kit attachment, skills.

    Idempotent: rows are updated in place and missing rows are created. Validates
    first (a refused manifest writes nothing); flushes, and leaves the commit to
    the caller. The manifest's `skills` are written into each named agent's
    workspace as desk-owned files — `skill_texts` carries their markdown (the CLI
    reads it from the application's `/api/skills/<name>`).
    """
    validate_manifest(manifest)
    base = base_url.rstrip("/")
    tools = [await _ensure_tool(db, spec, base) for spec in manifest["tools"]]
    kit = await _ensure_kit(db, manifest["kit"])
    created_members = 0
    for tool in tools:
        if await _ensure_member_and_grant(db, kit, tool):
            created_members += 1
    builtin_tools: list[str] = []
    builtin_missing: list[str] = []
    for slug in manifest["kit"].get("builtin_tools", []):
        found, created = await _ensure_builtin_grant(db, kit, slug)
        if not found:
            builtin_missing.append(slug)
            continue
        builtin_tools.append(slug)
        if created:
            created_members += 1
    macros = [
        await _ensure_macro_topic(db, topic)
        for topic in manifest.get("macro_topics", [])
    ]
    attached: list[str] = []
    already: list[str] = []
    unresolved: list[str] = []
    resolved: list[Agent] = []
    for key in agents or []:
        agent = await _resolve_agent(db, key)
        if agent is None:
            unresolved.append(key)
            continue
        resolved.append(agent)
        if await AgentKitService(db).attach(agent.id, kit.id):
            attached.append(f"{agent.name} ({agent.id})")
        else:
            already.append(f"{agent.name} ({agent.id})")
    skill_names = list(manifest.get("skills") or [])
    skills_report: list[dict[str, Any]] = []
    if skill_names and resolved:
        texts = dict(skill_texts or {})
        missing_texts = [name for name in skill_names if name not in texts]
        if missing_texts:
            raise ManifestError(
                f"skills {', '.join(missing_texts)} are declared but their markdown "
                "was not fetched — pass skill_texts (the CLI reads /api/skills/<name>)"
            )
        for agent in resolved:
            skills_report.append(_install_skills(agent, skill_names, texts))
        await db.flush()
    team_report: dict[str, Any] | None = None
    if manifest.get("team") is not None:
        team_report = await _ensure_team(db, manifest["team"], resolved)
    application = manifest.get("application") or {}
    return {
        "application": application.get("name") or application.get("key") or "application",
        "kit": kit.name,
        "kit_id": kit.id,
        "tools": [tool.slug for tool in tools] + builtin_tools,
        "builtin_missing": builtin_missing,
        "members_created": created_members,
        "macros": macros,
        "skills": skills_report,
        "team": team_report,
        "attached": attached,
        "already": already,
        "unresolved": unresolved,
        "base_url": base,
    }


async def main(argv: list[str] | None = None) -> int:
    from app.core.dependencies import get_db

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--app",
        help="an application's base URL — its manifest is read from /api/manifest",
    )
    source.add_argument(
        "--manifest",
        help="a manifest: a JSON file path or an http(s) URL",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="the base URL tool endpoints are built on (default: the manifest's origin "
        "or its service declaration)",
    )
    parser.add_argument(
        "--agents",
        default="",
        help="Comma-separated agent names or workspace keys to attach the kit to",
    )
    args = parser.parse_args(argv)

    source_url = (
        args.app.rstrip("/") + "/api/manifest" if args.app else args.manifest
    )
    manifest, manifest_url = load_manifest(source_url)
    validate_manifest(manifest)
    base = service_base_url(manifest, explicit=args.base_url, manifest_url=manifest_url)
    keys = [part.strip() for part in args.agents.split(",") if part.strip()]
    skill_names = [str(name) for name in manifest.get("skills") or []]
    skill_texts: dict[str, str] = {}
    if skill_names and keys:
        try:
            skill_texts = fetch_skills(base, skill_names)
        except ManifestError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1

    async for db in get_db():
        result = await provision_manifest(
            db, manifest, base_url=base, agents=keys, skill_texts=skill_texts
        )
        await db.commit()
        print(f"application: {result['application']}")
        print(f"kit: {result['kit']} ({result['kit_id']}) at {result['base_url']}")
        print(f"tools: {', '.join(result['tools'])}")
        print(f"kit memberships/grants created: {result['members_created']}")
        for macros in result["macros"]:
            print(
                f"macros: meta topic '{macros['meta_topic']}' "
                f"{'created' if macros['meta_topic_created'] else 'present'}; "
                f"sets created: {macros['sets_created']}; "
                f"present: {macros['sets_present']}"
            )
        for entry in result.get("skills", []):
            wrote = ", ".join(entry["written"]) or "up to date"
            print(f"  skills → {entry['agent']}: {wrote}")
            if entry.get("removed"):
                print(f"    removed: {', '.join(entry['removed'])}")
            if entry.get("skipped"):
                print(f"    ⚠ skipped: {entry['skipped']}")
        team = result.get("team")
        if team is not None:
            added = ", ".join(team["added"]) or "none"
            present = ", ".join(team["present"])
            print(
                f"team: '{team['name']}' ({team['id']}) "
                f"{'created' if team['created'] else 'present'}; added: {added}"
                + (f"; already in: {present}" if present else "")
            )
        for name in result["attached"]:
            print(f"  attached: {name}")
        for name in result["already"]:
            print(f"  already attached: {name}")
        for key in result["unresolved"]:
            print(f"  ⚠ unresolved agent: {key}")
        for slug in result["builtin_missing"]:
            print(
                f"  ⚠ builtin tool row missing: {slug} — start the app once "
                "(auto_sync_tools) and re-run to grant it"
            )
        return 1 if result["unresolved"] else 0
    return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
