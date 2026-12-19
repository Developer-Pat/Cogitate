"""
DuckDuckGo Web Search Tool Handler.

Provides real-time web search capabilities using DuckDuckGo.
No API key required - uses the ddgs library.
"""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Any, Dict, List

logger = logging.getLogger(__name__)

# THE REGION DEFAULT AND ITS GUARD (2026-12-17, the clean-room matrix finding).
# ddgs parses a region as `<country>-<lang>`: its engines split it and build hosts and locales
# from it (`wikipedia` dials `{lang}.wikipedia.org`; bing/google/brave take the country).
# `wt-wt` was the OLD library's spelling of "no region"; ddgs's own default is `us-en`, and
# `wt-wt` made the Wikipedia engine dial `wt.wikipedia.org` — no DNS record — so a query the
# other engines could not answer failed with `DNSError` (measured 2026-12-17 on a clean-room
# clone and the host). A stored "wt-wt" in an existing install's config is translated here.
DEFAULT_REGION = "us-en"
_REGION_SHAPE = re.compile(r"^[a-z]{2}-[a-z]{2}$")

# The two engines ddgs's `auto` backend queries FIRST (`ddgs.DDGS._get_engines`) and the ones
# whose failure the retry below removes.
HEAD_ENGINES = ("wikipedia", "grokipedia")


def normalize_region(region: Any) -> str:
    """A region ddgs can parse — ``xx-yy`` — else the library default ``us-en``.

    The retired ``wt-wt`` (and anything malformed, which would crash an engine's
    ``split('-')``) becomes ``us-en`` rather than reaching the engines verbatim.
    """
    text = str(region or "").strip().lower()
    if text != "wt-wt" and _REGION_SHAPE.match(text):
        return text
    return DEFAULT_REGION


def _text_backend_excluding(excluded: tuple[str, ...]) -> str:
    """The comma-separated text-engine list ddgs takes as ``backend=``, minus ``excluded``."""
    try:
        from ddgs.engines import ENGINES
    except Exception:  # a ddgs layout change must not turn a retry into a crash
        return ""
    return ",".join(sorted(name for name in ENGINES.get("text", {}) if name not in excluded))


class DuckDuckGoTool:
    """
    DuckDuckGo web search tool for AI agents.

    Tags:
        - op:read
        - op:search
        - purpose:research
        - source:web
        - safe
        - text

    Operations:
        - search: Search the web using DuckDuckGo

    Features:
        - No API key required
        - AI-optimized concise results
        - Configurable result count
        - Region and time filtering
        - Graceful error handling
    """

    name = "DuckDuckGo"
    slug = "duckduckgo"
    capability = "web-search"
    description = "Search the web for real-time information using DuckDuckGo (no API key needed)"
    tags = [
        "op:read",
        "op:search",
        "purpose:research",
        "source:web",
        "safe",
        "text",
    ]
    icon = "search"
    color = "#DE5833"  # DuckDuckGo orange

    # Conservative defaults to avoid rate limiting
    MAX_RESULTS_DEFAULT = 5
    MAX_RESULTS_MAX = 15

    config_schema = {
        "type": "object",
        "properties": {
            "max_results": {
                "type": "integer",
                "default": 5,
                "minimum": 1,
                "maximum": 15,
                "description": "Maximum number of search results to return",
            },
            "region": {
                "type": "string",
                "default": DEFAULT_REGION,
                "description": "Search region: 'us-en' (US/English), 'uk-en', 'de-de', 'fr-fr', etc.",
            },
            "time": {
                "type": "string",
                "enum": ["d", "w", "m", "y", ""],
                "default": "",
                "description": "Time filter: 'd' (day), 'w' (week), 'm' (month), 'y' (year), '' (any)",
            },
            "safe_search": {
                "type": "string",
                "enum": ["on", "moderate", "off"],
                "default": "moderate",
                "description": "Safe search level",
            },
        },
        "required": [],
    }

    arguments_schema = {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Search query string",
            },
            "max_results": {
                "type": "integer",
                "default": 5,
                "description": "Maximum number of search results to return",
            },
            "region": {
                "type": "string",
                "default": DEFAULT_REGION,
                "description": "Search region (e.g., 'us-en', 'uk-en')",
            },
            "time": {
                "type": "string",
                "enum": ["d", "w", "m", "y", ""],
                "default": "",
                "description": "Time filter: 'd' (day), 'w' (week), 'm' (month), 'y' (year), '' (any)",
            },
            "safe_search": {
                "type": "boolean",
                "default": True,
                "description": "Enable safe search filtering",
            },
        },
        "required": ["query"],
    }

    async def execute(self, config: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """
        Execute DuckDuckGo web search.

        Args:
            config: Tool configuration (max_results, region, time, safe_search)
            **kwargs: Search parameters (query, max_results, region, time)

        Returns:
            Dictionary with success status and search results
        """
        # Validate query
        query = kwargs.get("query", "").strip()
        if not query:
            logger.warning("DuckDuckGo tool called with empty query")
            return {
                "success": False,
                "error": "No query provided. Please specify what you want to search for.",
                "error_type": "ValidationError",
                "user_message": "Please provide a search query.",
            }

        # Get parameters (kwargs override config)
        max_results = kwargs.get("max_results", config.get("max_results", self.MAX_RESULTS_DEFAULT))
        region = kwargs.get("region", config.get("region", DEFAULT_REGION))
        time_filter = kwargs.get("time", config.get("time", ""))
        safe_search = kwargs.get("safe_search", config.get("safe_search", "moderate"))

        # Validate max_results — THE STRING GUARD (2026-08-24, Bob's
        # first search): the LLM passed max_results="10" (a string —
        # the schema says integer but tool-calling models are sloppy);
        # min("10", 20) crashed with the '<' TypeError and the search
        # failed. Coerce + clamp, never compare raw.
        try:
            max_results = int(max_results)
        except (TypeError, ValueError):
            max_results = self.MAX_RESULTS_DEFAULT
        max_results = max(1, min(max_results, self.MAX_RESULTS_MAX))

        logger.info(
            f"DuckDuckGo search: '{query}' (max_results={max_results}, region={region}, time={time_filter})"
        )

        try:
            # Run sync duckduckgo-search in thread pool to avoid blocking event loop
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None,
                self._search_sync,
                query,
                max_results,
                region,
                time_filter,
                safe_search,
            )

            if not results:
                return {
                    "success": True,
                    "query": query,
                    "results_count": 0,
                    "results": [],
                    "message": "No results found for this query.",
                }

            # Format results for LLM consumption
            formatted_results = []
            for i, r in enumerate(results, 1):
                formatted_results.append({
                    "rank": i,
                    "title": r.get("title", "Untitled"),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                })

            response = {
                "success": True,
                "query": query,
                "results_count": len(formatted_results),
                "results": formatted_results,
            }

            logger.info(f"DuckDuckGo search complete: {len(formatted_results)} results")
            return response

        except ImportError:
            logger.error("ddgs library not installed")
            return {
                "success": False,
                "error": "DuckDuckGo search library is not installed. Please contact the administrator.",
                "error_type": "ConfigurationError",
                "user_message": "The DuckDuckGo search tool is not properly configured.",
            }
        except Exception as e:
            logger.error(f"DuckDuckGo search failed: {str(e)}", exc_info=True)
            return {
                "success": False,
                "error": f"Search failed: {str(e)}",
                "error_type": "UnknownError",
                "user_message": "An unexpected error occurred during the search. Please try again.",
            }

    def _search_sync(
        self,
        query: str,
        max_results: int,
        region: str,
        time_filter: str,
        safe_search: str,
    ) -> List[Dict[str, str]]:
        """
        Synchronous DuckDuckGo search (runs in thread pool).

        Args:
            query: Search query
            max_results: Maximum number of results
            region: Search region
            time_filter: Time filter (d/w/m/y/empty)
            safe_search: Safe search level

        Returns:
            List of result dicts with title, href, body
        """
        from ddgs import DDGS

        # Map safe_search string to boolean
        safe = safe_search != "off"
        options = dict(
            region=normalize_region(region),
            safesearch="moderate" if safe else "off",
            timelimit=time_filter if time_filter else None,
            max_results=max_results,
        )

        # ONE ENGINE'S DNS MISS MUST NOT FAIL THE WHOLE SEARCH: with `backend="auto"` ddgs runs
        # the head engines first and, when NO engine answered, re-raises the last engine's error —
        # so one unreachable host read as the search's failure. One retry, without those engines;
        # the first error stands if the retry also fails.
        with DDGS() as ddgs:
            try:
                return list(ddgs.text(query, **options))
            except Exception as first_error:
                fallback_backend = _text_backend_excluding(HEAD_ENGINES)
                if fallback_backend:
                    try:
                        return list(ddgs.text(query, backend=fallback_backend, **options))
                    except Exception:
                        logger.info("DuckDuckGo retry without %s failed too", HEAD_ENGINES)
                raise first_error
