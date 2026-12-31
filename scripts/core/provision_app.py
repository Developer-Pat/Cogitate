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

What it installs, it records: a JSON record (`data/provisioned/<application-key>.json`)
names the tools, the kit, the macro topics, the skills and the team it wired. `--remove`
reads that record — not the manifest, which may have stopped declaring a name — and
removes exactly those rows (a builtin tool, a collection or a skill the record never
named survives), then deletes the record.

Usage:
    uv run python scripts/core/provision_app.py --app http://127.0.0.1:8787 --agents bob,reporter-probe
    uv run python scripts/core/provision_app.py --manifest path/to/desk.json --base-url http://127.0.0.1:8787
    uv run python scripts/core/provision_app.py --app http://127.0.0.1:8787 --remove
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
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.agent_kits.model import AgentKit
from app.domain.agent_kits.service import AgentKitService
from app.domain.collections.models import Collection, CollectionItem
from app.domain.tools.capabilities import GRAS, is_keyed, is_valid_capability, tier_for
from app.domain.tools.models import Tool
from app.domain.tools.tool_permission_models import ToolCollectionPermission
from app.infrastructure.database.models import Agent, MacroSet, MetaTopic

MANIFEST_FORMAT_VERSION = "1.0"
DEFAULT_TOOL_TIMEOUT_MS = 30_000
SLUG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
WIRING_RECORD_SUBDIR = "provisioned"


class ManifestError(ValueError):
    """A manifest the host refuses — validated before anything is written."""


DESK_SKILLS_FILE = ".desk-skills.json"


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def wiring_record_dir() -> Path:
    """Where the host keeps one wiring record per provisioned application."""
    from app.core.config import Paths

    return Paths.data_dir / WIRING_RECORD_SUBDIR


def wiring_record_key(manifest: dict[str, Any]) -> str:
    """The record's file stem: the application key, else a slug of the kit's name."""
    application = manifest.get("application") or {}
    key = str(application.get("key") or "").strip()
    if key and SLUG_PATTERN.match(key):
        return key
    name = str((manifest.get("kit") or {}).get("name") or "application")
    return re.sub(r"[^a-z0-9._-]+", "-", name.lower()).strip("-") or "application"


def _read_wiring_record(record_dir: Path, key: str) -> dict[str, Any] | None:
    """The record file as a dict, or None when it is absent or unreadable."""
    path = Path(record_dir) / f"{key}.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _record_from_manifest(
    manifest: dict[str, Any], *, base_url: str, agents: list[str]
) -> dict[str, Any]:
    """What a provisioning installs — the shape the record keeps and `--remove` reads."""
    application = manifest.get("application") or {}
    kit = manifest["kit"]
    team = manifest.get("team")
    return {
        "application": application.get("name") or application.get("key") or "application",
        "application_key": wiring_record_key(manifest),
        "base_url": base_url,
        "tools": [spec["slug"] for spec in manifest["tools"]],
        "builtin_tools": list(kit.get("builtin_tools", [])),
        "kit": kit["name"],
        "macro_topics": [
            {
                "name": topic["name"],
                "sets": [
                    {"topic": subtopic["topic"], "name": subtopic["name"]}
                    for subtopic in topic.get("subtopics", [])
                ],
            }
            for topic in manifest.get("macro_topics", [])
        ],
        "skills": list(manifest.get("skills") or []),
        "team": team.get("name") if isinstance(team, dict) else None,
        "agents": list(agents),
    }


def _merge_records(
    old: dict[str, Any] | None, new: dict[str, Any]
) -> dict[str, Any]:
    """Union the record's name lists — a manifest that drops a name still has it removed.

    A re-provision rewrites the record with the current manifest; without the union a
    tool the application stopped declaring would vanish from the record and survive the
    `--remove` as an orphan.
    """
    if not old:
        merged = dict(new)
        merged["provisioned_at"] = _now()
        merged["updated_at"] = merged["provisioned_at"]
        return merged
    merged = dict(new)
    merged["provisioned_at"] = old.get("provisioned_at") or _now()
    merged["updated_at"] = _now()
    for name in ("tools", "builtin_tools", "skills", "agents"):
        merged[name] = sorted(
            {str(v) for v in old.get(name) or []} | {str(v) for v in new.get(name) or []}
        )
    merged["team"] = new.get("team") or old.get("team")
    remaining = {
        str(topic.get("name")): topic
        for topic in old.get("macro_topics") or []
        if isinstance(topic, dict)
    }
    topics: list[dict[str, Any]] = []
    for topic in new.get("macro_topics") or []:
        prior = remaining.pop(str(topic["name"]), None)
        sets = [dict(entry) for entry in topic.get("sets") or []]
        seen = {(entry["topic"], entry["name"]) for entry in sets}
        for entry in (prior or {}).get("sets") or []:
            if isinstance(entry, dict) and (entry.get("topic"), entry.get("name")) not in seen:
                sets.append(dict(entry))
                seen.add((entry.get("topic"), entry.get("name")))
        topics.append({"name": topic["name"], "sets": sets})
    topics.extend(remaining.values())
    merged["macro_topics"] = topics
    return merged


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


def _remove_desk_skills(agent: Agent) -> dict[str, Any]:
    """Remove the desk-owned skills ONE agent's workspace record names — and only those.

    The record (`skills/.desk-skills.json`) is the ownership trail: a package-owned or
    grown skill is not in it and is never touched. An agent with no record is a no-op.
    """
    from app.domain.agents import workspace as ws

    key = agent.workspace_key or ""
    if not key:
        return {"agent": agent.name, "removed": [], "skipped": "no workspace_key"}
    root = ws.AGENTS_ROOT / key
    skills_dir = root / "skills"
    record_path = skills_dir / DESK_SKILLS_FILE
    if not record_path.is_file():
        return {
            "agent": f"{agent.name} ({agent.id})",
            "removed": [],
            "skipped": "no desk-skills record",
        }
    owned = _read_desk_skills_record(record_path)
    removed: list[str] = []
    for name in owned:
        target = skills_dir / f"{name}.skill.md"
        if target.is_file():
            target.unlink()
        removed.append(name)

    current = list(agent.skills or [])
    kept = [name for name in current if name not in owned]
    if kept != current:
        agent.skills = kept

    record_path.unlink()
    agent_json_path = root / "agent.json"
    if agent_json_path.is_file():
        agent_json_path.write_text(json.dumps(ws.agent_json(agent), indent=2), encoding="utf-8")
    return {"agent": f"{agent.name} ({agent.id})", "removed": removed}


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
    record_dir: Path | None = None,
) -> dict[str, Any]:
    """Install a manifest's wiring — tools, kit, macro topics, kit attachment, skills.

    Idempotent: rows are updated in place and missing rows are created. Validates
    first (a refused manifest writes nothing); flushes, and leaves the commit to
    the caller. The manifest's `skills` are written into each named agent's
    workspace as desk-owned files — `skill_texts` carries their markdown (the CLI
    reads it from the application's `/api/skills/<name>`).

    `record_dir` names the directory the wiring record is written under (the CLI
    passes `wiring_record_dir()`): the record unions across re-runs and is what
    `unprovision_manifest` removes by.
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
    record_path: str | None = None
    if record_dir is not None:
        key = wiring_record_key(manifest)
        fresh = _record_from_manifest(
            manifest,
            base_url=base,
            agents=[agent.workspace_key or agent.name for agent in resolved],
        )
        merged = _merge_records(_read_wiring_record(record_dir, key), fresh)
        target = Path(record_dir) / f"{key}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
        record_path = str(target)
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
        "record": record_path,
    }


async def unprovision_manifest(
    db: AsyncSession,
    record: dict[str, Any],
    *,
    agents: list[str] | None = None,
) -> dict[str, Any]:
    """Remove what a wiring record names — the mirror of `provision_manifest`.

    Removes only the rows the record names: the tool rows (type `http` and not
    builtin), the kit collection with its member rows, grants and agent attachments,
    the macro topics and their sets, the desk skills each workspace's
    `.desk-skills.json` record owns, and the named agents' membership of the team
    (`agents` narrows or widens the record's own list). A builtin tool, a collection
    or a skill the record never named survives, and the team collection itself is
    kept — it may hold members the user added. Flushes; the caller commits.
    """
    keys = [k for k in (agents if agents is not None else record.get("agents") or []) if k]
    resolved: dict[str, Agent | None] = {}
    for key in keys:
        resolved[key] = await _resolve_agent(db, key)

    skills_report: list[dict[str, Any]] = []
    for key, agent in resolved.items():
        if agent is None:
            skills_report.append({"agent": key, "removed": [], "skipped": "unresolved agent"})
            continue
        skills_report.append(_remove_desk_skills(agent))

    team_report: dict[str, Any] | None = None
    team_name = record.get("team")
    if team_name:
        team = (
            await db.execute(
                select(Collection).where(
                    Collection.name == team_name, Collection.entity_type == "agent"
                )
            )
        ).scalars().first()
        removed_members: list[str] = []
        if team is not None:
            for agent in resolved.values():
                if agent is None:
                    continue
                member = (
                    await db.execute(
                        select(CollectionItem).where(
                            CollectionItem.collection_id == team.id,
                            CollectionItem.entity_type == "agent",
                            CollectionItem.entity_id == str(agent.id),
                        )
                    )
                ).scalars().first()
                if member is not None:
                    await db.delete(member)
                    removed_members.append(agent.name)
        team_report = {"name": team_name, "removed": removed_members, "kept": team is not None}

    macros_report: list[dict[str, Any]] = []
    for topic in record.get("macro_topics") or []:
        if not isinstance(topic, dict) or not topic.get("name"):
            continue
        name = str(topic["name"])
        entry: dict[str, Any] = {
            "meta_topic": name,
            "meta_topic_removed": False,
            "sets_removed": [],
            "sets_missing": [],
        }
        meta = (
            await db.execute(
                select(MetaTopic).where(MetaTopic.user_key == "default", MetaTopic.name == name)
            )
        ).scalars().first()
        if meta is not None:
            await db.delete(meta)
            entry["meta_topic_removed"] = True
        for subtopic in topic.get("sets") or []:
            if not isinstance(subtopic, dict):
                continue
            row = (
                await db.execute(
                    select(MacroSet).where(
                        MacroSet.user_key == "default",
                        MacroSet.topic == subtopic.get("topic"),
                        MacroSet.name == subtopic.get("name"),
                    )
                )
            ).scalars().first()
            if row is None:
                entry["sets_missing"].append(subtopic.get("topic"))
                continue
            await db.delete(row)
            entry["sets_removed"].append(subtopic.get("topic"))
        macros_report.append(entry)

    kit_report: dict[str, Any] = {"name": record.get("kit"), "removed": False}
    kit_name = record.get("kit")
    if kit_name:
        kit = (
            await db.execute(
                select(Collection).where(
                    Collection.name == kit_name, Collection.entity_type == "tool"
                )
            )
        ).scalars().first()
        if kit is not None:
            # the member rows go with the collection (its ORM cascade); the grants and
            # agent attachments are removed here so the delete never leans on the
            # connection's foreign-key pragma
            grants = (
                await db.execute(
                    select(ToolCollectionPermission).where(
                        ToolCollectionPermission.collection_id == kit.id
                    )
                )
            ).scalars().all()
            for grant in grants:
                await db.delete(grant)
            attachments = (
                await db.execute(select(AgentKit).where(AgentKit.kit_id == kit.id))
            ).scalars().all()
            for attachment in attachments:
                await db.delete(attachment)
            await db.delete(kit)
            kit_report["removed"] = True

    tools_report: dict[str, Any] = {"removed": [], "missing": []}
    for slug in record.get("tools") or []:
        tool = (await db.execute(select(Tool).where(Tool.slug == slug))).scalars().first()
        if tool is None or tool.is_builtin or tool.type != "http":
            tools_report["missing"].append(slug)
            continue
        stored_id = _stored_entity_id(tool.id)
        members = (
            await db.execute(
                select(CollectionItem).where(
                    CollectionItem.entity_type == "tool",
                    CollectionItem.entity_id == stored_id,
                )
            )
        ).scalars().all()
        for member in members:
            await db.delete(member)
        grants = (
            await db.execute(
                select(ToolCollectionPermission).where(
                    ToolCollectionPermission.tool_id == stored_id
                )
            )
        ).scalars().all()
        for grant in grants:
            await db.delete(grant)
        await db.delete(tool)
        tools_report["removed"].append(slug)

    await db.flush()
    return {
        "application": record.get("application") or "",
        "base_url": record.get("base_url"),
        "skills": skills_report,
        "team": team_report,
        "macros": macros_report,
        "kit": kit_report,
        "tools": tools_report,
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
    parser.add_argument(
        "--remove",
        action="store_true",
        help="remove the wiring instead of installing it — the record provision wrote is "
        "the authority (a missing record falls back to what the manifest declares now); "
        "with --agents, only those agents' skills and team membership are removed",
    )
    args = parser.parse_args(argv)

    source_url = (
        args.app.rstrip("/") + "/api/manifest" if args.app else args.manifest
    )
    manifest, manifest_url = load_manifest(source_url)
    validate_manifest(manifest)
    base = service_base_url(manifest, explicit=args.base_url, manifest_url=manifest_url)
    keys = [part.strip() for part in args.agents.split(",") if part.strip()]

    if args.remove:
        key = wiring_record_key(manifest)
        record_dir = wiring_record_dir()
        record = _read_wiring_record(record_dir, key)
        if record is None:
            record = _record_from_manifest(manifest, base_url=base, agents=keys)
            print("no wiring record — removing what the manifest declares now")
        async for db in get_db():
            removed = await unprovision_manifest(db, record, agents=keys or None)
            await db.commit()
            print(f"application: {removed['application']}")
            print(f"tools removed: {', '.join(removed['tools']['removed']) or 'none'}")
            if removed["tools"]["missing"]:
                print(
                    "  not found (or a builtin): "
                    + ", ".join(str(s) for s in removed["tools"]["missing"])
                )
            kit = removed["kit"]
            print(f"kit: '{kit['name']}' {'removed' if kit['removed'] else 'not found'}")
            for macros in removed["macros"]:
                print(
                    f"macros: meta topic '{macros['meta_topic']}' "
                    f"{'removed' if macros['meta_topic_removed'] else 'not found'}; "
                    f"sets removed: {macros['sets_removed']}; "
                    f"not found: {macros['sets_missing']}"
                )
            for entry in removed["skills"]:
                if entry.get("skipped"):
                    print(f"  skills → {entry['agent']}: skipped ({entry['skipped']})")
                else:
                    print(
                        f"  skills → {entry['agent']}: removed "
                        f"{', '.join(entry['removed']) or 'none'}"
                    )
            team = removed.get("team")
            if team is not None:
                print(
                    f"team: '{team['name']}' — removed: {', '.join(team['removed']) or 'none'}"
                    + ("; the collection is kept" if team["kept"] else "; not found")
                )
            path = record_dir / f"{key}.json"
            if path.is_file():
                path.unlink()
                print(f"wiring record removed: {path}")
            return 0
        return 1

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
            db,
            manifest,
            base_url=base,
            agents=keys,
            skill_texts=skill_texts,
            record_dir=wiring_record_dir(),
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
        if result.get("record"):
            print(f"wiring record: {result['record']}")
        return 1 if result["unresolved"] else 0
    return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
