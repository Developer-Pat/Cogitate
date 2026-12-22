"""Provision the News Desk tool surface — the `cogitate-news` app's six tools.

The desk archive is a separate application (`cogitate-news`); Cogitate reaches it only
through the DECLARATIVE (HTTP) tool tier (a tool row with `type: http` and an
`endpoint`, executed by POSTing the arguments as a JSON body). This script installs,
idempotently:

- the six tool rows — `news_file`, `news_read`, `news_board`, `news_subjects`,
  `source_policy_file`, `source_policy_lookup` — upserted by slug from the descriptors
  below (`NEWS_DESK_TOOLS`);
- the `News Desk` kit (a tool-typed collection) with those tools as members AND
  granted to the kit in `tool_collection_permissions` (a kit that only lists members
  grants nothing — the surface reads the permission rows);
- the **News Desk** meta topic with its sub-topic sets mapped A1..A4 (Desk Actions,
  Agent Related, Lens, Blocked or Filed Search; A5 stays open), create-if-missing;
- the kit on the reporter agents named in `--agents` (agent name or workspace key).

Usage:
    uv run python scripts/core/provision_news_desk.py --agents bob,reporter-probe

The app's base URL comes from COGITATE_NEWS_URL (default http://127.0.0.1:8787).
Re-running is safe: rows are updated in place, missing rows are created.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.agent_kits.service import AgentKitService
from app.domain.collections.models import Collection, CollectionItem
from app.domain.tools.models import Tool
from app.domain.tools.tool_permission_models import ToolCollectionPermission
from app.infrastructure.database.models import Agent, MacroSet, MetaTopic

DEFAULT_NEWS_DESK_URL = "http://127.0.0.1:8787"
NEWS_DESK_KIT = "News Desk"
NEWS_DESK_KIT_DESCRIPTION = (
    "The desk's own archive (cogitate-news) — file a headline, read one back, the board, "
    "the tracked subjects, and the source access policy list"
)

# THE NEWS DESK's ACTION KEYS — the desk's shared action bank, installed with the desk.
# Today the desk's install is this script; when an app-install mechanism exists the
# desk's macro sets travel with the application. The sub-topics map A1..A4 in order
# (A5 stays open). Create-if-missing only — a re-run never overwrites the user's edits.
NEWS_DESK_META_TOPIC = "News Desk"
NEWS_DESK_META_DESCRIPTION = (
    "The News Desk's action keys — shared desk verbs, the agent's own questions, "
    "the lens, and the blocked-or-filed search"
)
# (topic, name, description, prompts — f1..f5, blanks allowed)
NEWS_DESK_SUBTOPICS: list[tuple[str, str, str, list[str]]] = [
    (
        "Desk Actions",
        "Desk actions",
        "The shared desk verbs — file a headline, look back at old headlines",
        [
            "File the headlines above.",
            "File this under XXXX.",
            "Look through old headlines for XXXX.",
            "What is filed on XXXX?",
        ],
    ),
    (
        "Agent Related",
        "Agent related",
        "Ask the agent about itself — its beats, its macro sets",
        [
            "List your beats.",
            "List your macro sets.",
        ],
    ),
    (
        "Lens",
        "Lens",
        "Whose sources, whose language — the reporter's lens",
        [
            "Check local sources in the native language.",
        ],
    ),
    (
        "Blocked or Filed Search",
        "Blocked or filed search",
        "When a source is blocked or filed — name the blockage and vet open access",
        [
            "What is the nature of the blockage?",
            "Is the site XXXX open access?",
            "Can you work around the block, or is it the site's policy?",
            "Which of your sources are blocked?",
            "Vet your sources for open access.",
        ],
    ),
]

# Tools the desk kit also carries that are BUILTINS (not declarative rows this script
# writes): their tool rows are synced from the code registry at app startup, so the
# script only grants the existing row. `personal-macros` (Track D) is the agent's own
# macro sets — the reporters' prompt surface rides the desk kit.
DESK_KIT_BUILTIN_TOOLS = ["personal-macros"]

GRADES = ["sourced", "single-source", "infotainment", "opinion"]
POLICY_STATUSES = ["white", "gray", "black"]
POLICY_REASONS = ["open", "paywall", "rate_limit", "bot_wall", "robots", "other"]

# The descriptors — what the `cogitate-news` app publishes, as Cogitate tool rows.
# `path` is appended to the base URL. The contract test
# (`backend/tests/unit/tools/test_news_desk_contract.py`) checks every endpoint and
# argument against the app's own OpenAPI.
NEWS_DESK_TOOLS: list[dict] = [
    {
        "slug": "news_file",
        "name": "File Headline",
        "description": (
            "File a short headline into the News Desk archive (append-only): byline, area "
            "(broad, e.g. 'technology'), subject (specific, e.g. 'RAM prices'), a one-line "
            "headline, a short blurb, and the sources cited. Check news_subjects first and "
            "reuse the exact area and subject names the desk already tracks."
        ),
        "capability": "journal-write",
        "path": "/api/filings",
        "tags": ["op:write", "purpose:news-desk", "side-effects"],
        "arguments_schema": {
            "type": "object",
            "properties": {
                "byline": {
                    "type": "string",
                    "description": "Reporter workspace key (e.g. 'bob')",
                },
                "area": {"type": "string", "description": "Broad bucket (e.g. 'technology')"},
                "subject": {"type": "string", "description": "Specific subject (e.g. 'RAM prices')"},
                "headline": {"type": "string", "description": "One-line headline"},
                "blurb": {"type": "string", "description": "Short summary blurb"},
                "sources": {
                    "type": "array",
                    "description": "Cited sources — pick from your own source list",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "url": {"type": "string"},
                            "note": {"type": "string"},
                        },
                        "required": ["name"],
                    },
                },
                "sourcing_grade": {
                    "type": "string",
                    "enum": GRADES,
                    "description": "Optional: how well the story is sourced (recorded, not enforced)",
                },
            },
            "required": ["byline", "area", "subject", "headline", "blurb"],
        },
    },
    {
        "slug": "news_read",
        "name": "Read Filing",
        "description": "Read one filing from the News Desk archive by id.",
        "capability": "journal-read",
        "path": "/api/filings/read",
        "tags": ["op:read", "purpose:news-desk", "safe"],
        "arguments_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "integer", "description": "The filing id"},
            },
            "required": ["id"],
        },
    },
    {
        "slug": "news_board",
        "name": "News Board",
        "description": (
            "Read the News Desk board: the newest filings, newest first (area, subject, "
            "headline, blurb, byline, sources, time). Filter by area or subject; page back "
            "with before_id."
        ),
        "capability": "journal-read",
        "path": "/api/filings/board",
        "tags": ["op:read", "purpose:news-desk", "safe"],
        "arguments_schema": {
            "type": "object",
            "properties": {
                "area": {"type": "string", "description": "Only this area"},
                "subject": {"type": "string", "description": "Only this subject"},
                "limit": {
                    "type": "integer",
                    "description": "Page size, newest first (default 20, max 100)",
                },
                "before_id": {
                    "type": "integer",
                    "description": "Cursor: filings with a smaller id",
                },
            },
            "required": [],
        },
    },
    {
        "slug": "news_subjects",
        "name": "Desk Subjects",
        "description": (
            "List the subjects the News Desk tracks: area, subject, filing count, last "
            "filed time, alphabetical. Check it before filing so area and subject names "
            "match what already exists; filter by area."
        ),
        "capability": "journal-read",
        "path": "/api/subjects",
        "tags": ["op:read", "purpose:news-desk", "safe"],
        "arguments_schema": {
            "type": "object",
            "properties": {
                "area": {"type": "string", "description": "Only subjects in this area"},
            },
            "required": [],
        },
    },
    {
        "slug": "source_policy_file",
        "name": "File Source Policy",
        "description": (
            "Record a site's access policy in the desk's shared white / gray / black "
            "source access policy list (one current row per domain; filing a domain "
            "again replaces its entry). white = vetted open access; gray = a partial or "
            "soft limit (metered, paywalled, rate-limited); black = the site refuses "
            "automated access (bot wall, robots/AI policy, terms). A refusal is "
            "recorded, not worked around."
        ),
        "capability": "journal-write",
        "path": "/api/source-policies",
        "tags": ["op:write", "purpose:news-desk", "side-effects"],
        "arguments_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "The site's domain (e.g. 'reuters.com'); a URL is canonicalised to the host",
                },
                "status": {
                    "type": "string",
                    "enum": POLICY_STATUSES,
                    "description": "white (open access), gray (soft limit), black (refuses automated access)",
                },
                "reason": {
                    "type": "string",
                    "enum": POLICY_REASONS,
                    "description": "open · paywall · rate_limit · bot_wall · robots · other",
                },
                "evidence": {
                    "type": "string",
                    "description": "What you saw: the HTTP status, the robots.txt / FAQ line, what you could or could not read",
                },
                "evidence_url": {
                    "type": "string",
                    "description": "Optional: the policy page, robots.txt or article you probed",
                },
                "byline": {
                    "type": "string",
                    "description": "Reporter workspace key (e.g. 'bob')",
                },
            },
            "required": ["domain", "status", "reason", "evidence", "byline"],
        },
    },
    {
        "slug": "source_policy_lookup",
        "name": "Source Policy Lookup",
        "description": (
            "Look up the desk's shared source access policy list, by domain and/or "
            "status (white / gray / black). Check a domain before fetching it: a black "
            "entry means the site refuses automated access — do not fetch it, go to "
            "another source."
        ),
        "capability": "journal-read",
        "path": "/api/source-policies/lookup",
        "tags": ["op:read", "purpose:news-desk", "safe"],
        "arguments_schema": {
            "type": "object",
            "properties": {
                "domain": {
                    "type": "string",
                    "description": "Only this site's domain (e.g. 'reuters.com')",
                },
                "status": {
                    "type": "string",
                    "enum": POLICY_STATUSES,
                    "description": "Only entries with this status",
                },
            },
            "required": [],
        },
    },
]


def _stored_entity_id(tool_id: str) -> str:
    """The form `tools.id` is stored in: 32 hex characters, no dashes."""
    return str(tool_id).replace("-", "")


async def _ensure_tool(db: AsyncSession, spec: dict, base_url: str) -> Tool:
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
        "timeout_ms": 30000,
        "requires_auth": False,
        "tags": spec["tags"],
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


async def _ensure_kit(db: AsyncSession) -> Collection:
    kit = (
        await db.execute(
            select(Collection).where(
                Collection.name == NEWS_DESK_KIT, Collection.entity_type == "tool"
            )
        )
    ).scalars().first()
    if kit is None:
        kit = Collection(
            id=str(uuid.uuid4()),
            user_key="default",
            name=NEWS_DESK_KIT,
            description=NEWS_DESK_KIT_DESCRIPTION,
            entity_type="tool",
        )
        db.add(kit)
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


async def _ensure_builtin_grant(db: AsyncSession, kit: Collection, slug: str) -> tuple[bool, bool]:
    """Grant a BUILTIN tool to the kit. Returns (found, created).

    A builtin's tool row is written by the app's startup sync (auto_sync_tools), not by
    this script — `found=False` means the app has not synced the registry yet.
    """
    tool = (
        await db.execute(select(Tool).where(Tool.slug == slug))
    ).scalars().first()
    if tool is None:
        return False, False
    created = await _ensure_member_and_grant(db, kit, tool)
    return True, created


async def _ensure_desk_macros(db: AsyncSession) -> dict:
    """Install the News Desk meta topic + its sub-topic sets. Create-if-missing."""
    mappings = json.dumps([
        {"topic": topic, "slot_start": f"A{index + 1}"}
        for index, (topic, _name, _description, _prompts) in enumerate(NEWS_DESK_SUBTOPICS)
    ])
    meta = (
        await db.execute(
            select(MetaTopic).where(
                MetaTopic.user_key == "default",
                MetaTopic.name == NEWS_DESK_META_TOPIC,
            )
        )
    ).scalars().first()
    meta_created = False
    if meta is None:
        meta = MetaTopic(
            user_key="default",
            namespace="agent",
            name=NEWS_DESK_META_TOPIC,
            description=NEWS_DESK_META_DESCRIPTION,
            topic_mappings=mappings,
            is_active=True,
        )
        db.add(meta)
        await db.flush()
        meta_created = True

    created: list[str] = []
    present: list[str] = []
    for index, (topic, name, description, prompts) in enumerate(NEWS_DESK_SUBTOPICS):
        existing = (
            await db.execute(
                select(MacroSet).where(
                    MacroSet.user_key == "default",
                    MacroSet.topic == topic,
                    MacroSet.name == name,
                )
            )
        ).scalars().first()
        if existing is not None:
            present.append(topic)
            continue
        slots = prompts + [None] * (5 - len(prompts))
        db.add(
            MacroSet(
                user_key="default",
                namespace="agent",
                topic=topic,
                name=name,
                description=description,
                is_active=True,
                sort_order=index,
                **{f"f{i + 1}_macro": prompt for i, prompt in enumerate(slots)},
            )
        )
        await db.flush()
        created.append(topic)

    return {
        "meta_topic": NEWS_DESK_META_TOPIC,
        "meta_topic_created": meta_created,
        "sets_created": created,
        "sets_present": present,
    }


async def provision(
    db: AsyncSession,
    agents: list[str] | None = None,
    base_url: str | None = None,
) -> dict:
    """Install the desk's tool rows, the News Desk kit, the desk's A-keys, and attach the kit. Idempotent."""
    base = (base_url or os.environ.get("COGITATE_NEWS_URL") or DEFAULT_NEWS_DESK_URL).rstrip("/")
    tools = [await _ensure_tool(db, spec, base) for spec in NEWS_DESK_TOOLS]
    kit = await _ensure_kit(db)
    created_members = 0
    for tool in tools:
        if await _ensure_member_and_grant(db, kit, tool):
            created_members += 1
    builtin_tools: list[str] = []
    builtin_missing: list[str] = []
    for slug in DESK_KIT_BUILTIN_TOOLS:
        found, created = await _ensure_builtin_grant(db, kit, slug)
        if not found:
            builtin_missing.append(slug)
            continue
        builtin_tools.append(slug)
        if created:
            created_members += 1
    macros = await _ensure_desk_macros(db)

    attached: list[str] = []
    already: list[str] = []
    unresolved: list[str] = []
    for key in agents or []:
        agent = await _resolve_agent(db, key)
        if agent is None:
            unresolved.append(key)
            continue
        if await AgentKitService(db).attach(agent.id, kit.id):
            attached.append(f"{agent.name} ({agent.id})")
        else:
            already.append(f"{agent.name} ({agent.id})")
    await db.commit()
    return {
        "kit": kit.name,
        "kit_id": kit.id,
        "tools": [tool.slug for tool in tools] + builtin_tools,
        "builtin_missing": builtin_missing,
        "members_created": created_members,
        "macros": macros,
        "attached": attached,
        "already": already,
        "unresolved": unresolved,
        "base_url": base,
    }


async def main(argv: list[str] | None = None) -> int:
    from app.core.dependencies import get_db

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--agents",
        default="",
        help="Comma-separated agent names or workspace keys to attach the kit to",
    )
    parser.add_argument("--url", default=None, help="cogitate-news base URL")
    args = parser.parse_args(argv)
    keys = [part for part in args.agents.split(",") if part.strip()]

    async for db in get_db():
        result = await provision(db, agents=keys, base_url=args.url)
        print(f"kit: {result['kit']} ({result['kit_id']}) at {result['base_url']}")
        print(f"tools: {', '.join(result['tools'])}")
        print(f"kit memberships/grants created: {result['members_created']}")
        macros = result["macros"]
        print(
            f"macros: meta topic '{macros['meta_topic']}' "
            f"{'created' if macros['meta_topic_created'] else 'present'}; "
            f"sets created: {macros['sets_created']}; present: {macros['sets_present']}"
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
