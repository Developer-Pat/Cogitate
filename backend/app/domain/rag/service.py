"""
RAG ingest domain service.

Provides ``RagIngestService`` — the orchestrator for RAG documentation ingestion.
Manages the status file, discovers files, runs incremental checks, and delegates
to ``DocVectorStore`` for chunking/embedding/indexing.

Designed to be called from both the REST API (via ``asyncio.create_task``) and
the CLI script (``scripts/core/ingest_docs_for_rag.py``).
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import os
import sqlite3
import tempfile
import time
from datetime import datetime, timezone
from fnmatch import fnmatch
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

from app.core.config import BASE_DIR, Paths
from app.core.system_manager import SystemManagerConfig
from app.domain.providers.embeddings import (
    EmbeddingService,
    configuration_note,
    declared_width_of,
)
from app.domain.rag.schemas import (
    IngestProgress,
    IngestResult,
    IngestStatusFile,
    RagHealthConfig,
    RagStatusResponse,
)

logger = logging.getLogger(__name__)

# ─── Constants ────────────────────────────────────────────────────────────────

STATUS_FILE = str(Paths.rag_status_file)

# Directories to ingest (relative to project root).
#
# ⚠️ COUPLING WARNING ⚠️
# This list determines what documents are vector-indexed and searchable via
# the doc-reader tool's ``semantic_search`` operation.  If you narrow this
# list, agents will no longer be able to find documents outside
# these directories via semantic search — even though the doc-reader's
# ``read`` / ``search`` operations may still have filesystem access to them
# (see ``doc_reader.py:ALLOWED_BASE_DIRS``).
#
# When modifying this list, also consider updating ``ALLOWED_BASE_DIRS`` in
# ``backend/app/domain/tools/builtin/doc_reader.py`` to keep the two in sync.
INGESTION_DIRS: List[str] = [
    # PHASE-4 (2026-08-18, the user's call): the WHOLE wiki — the
    # knowledge surface the RAG exists to serve. The 547-doc index
    # was built from roughly this surface before the wiki grew;
    # entities + dev-notes alone shrank it to 82.
    "wiki/entities",
    "wiki/dev-notes",
    "wiki/atlas",
    "wiki/help",
    "wiki/docs",
    "wiki/references",
]

# Allowed file extensions — only markdown for now.
ALLOWED_EXTENSIONS: Set[str] = {".md"}

# Denied path patterns — prevent indexing of non-documentation artifacts.
DENIED_PATTERNS: List[str] = [
    ".env",
    ".venv",
    "node_modules",
    "__pycache__",
    "display-tests",  # test artifacts — not knowledge (Phase 4)
    "_archive",  # archived docs — stale by definition (Phase 4)
    "*.db",
    "*.sqlite",
    "*.log",
    "backend/app",
]


# ─── File Discovery Helpers ───────────────────────────────────────────────────


def _matches_denied(path: str, patterns: List[str]) -> bool:
    """Check if *path* matches any of the denied patterns.

    Uses :func:`fnmatch.fnmatch` for glob-style matching (e.g. ``*.db``),
    and also checks if the pattern appears as a path component.
    """
    for pattern in patterns:
        if fnmatch(path, pattern):
            return True
        # Check if pattern matches any path component
        normalized = "/" + pattern.lstrip("/")
        if normalized in path:
            return True
    return False


# ─── What a run would cost ───────────────────────────────────────────────────
#
# MEASURED, NOT ASSUMED (2026-11-26, after the chunk/embed contract was fixed): the six roots hold
# 2,449,815 characters and the chunker produces **4,746 chunks** at a 2,000-character cap — about
# **516 characters a chunk**. Heading-aware splitting (and paragraph accumulation) sets the count, not
# size, so estimating from the cap alone would be wrong by a factor of four. Re-measure this after any
# change to the chunker or its cap — it is a property of both.
CHARS_PER_CHUNK_ESTIMATE = 516
# Until an install has run its own whole corpus, this prices a run — and it is OUR OWN measurement,
# not a guess: 6.62 s a chunk over 623 files / 4 734 chunks on the CPU-only Xeon (2026-11-27). It is a
# property of the corpus SHAPE as much as the machine, so it is LABELLED as a default on every surface
# and any install's own run replaces it. (5.0 was the previous placeholder and understated by 24 %.)
DEFAULT_RATE_S_PER_CHUNK = 6.6


def estimate_ingest(
    ingest_dirs: Optional[List[str]] = None,
    rate_s_per_chunk: Optional[float] = None,
) -> dict:
    """Price a run: files, bytes, chunks and minutes for each root, then a total.

    The walk is the app's own discovery (`discover_files`), so the file counts are exactly what the run
    would see — denied patterns, extensions and all. The chunk count and the minutes are **estimates**:
    one calibrated ratio and one measured rate, both reported in the payload so no surface can present
    them as a promise.
    """
    roots = list(ingest_dirs or INGESTION_DIRS)
    measured_rate = (
        rate_s_per_chunk
        if rate_s_per_chunk is not None and rate_s_per_chunk > 0
        else None
    )
    measured = measured_rate is not None
    rate = float(measured_rate) if measured_rate is not None else DEFAULT_RATE_S_PER_CHUNK

    rows: List[Dict[str, object]] = []
    total_files = total_bytes = total_chunks = 0
    for root in roots:
        found = discover_files(ingest_dirs=[root], project_root=BASE_DIR)
        sizes = []
        for path, _rel in found:
            try:
                sizes.append(path.stat().st_size)
            except OSError:
                sizes.append(0)
        chunks = sum(max(1, math.ceil(size / CHARS_PER_CHUNK_ESTIMATE)) for size in sizes)
        rows.append(
            {
                "dir": root,
                "files": len(found),
                "bytes": sum(sizes),
                "chunks": chunks,
                "minutes": round(chunks * rate / 60, 1),
            }
        )
        total_files += len(found)
        total_bytes += sum(sizes)
        total_chunks += chunks

    return {
        "dirs": rows,
        "total": {
            "files": total_files,
            "bytes": total_bytes,
            "chunks": total_chunks,
            "minutes": round(total_chunks * rate / 60, 1),
        },
        "rate_s_per_chunk": rate,
        "rate_source": "last run" if measured else "default (this install has not measured one yet)",
        "chars_per_chunk": CHARS_PER_CHUNK_ESTIMATE,
        "estimated": True,
    }


def discover_files(
    ingest_dirs: Optional[List[str]] = None,
    allowed_extensions: Optional[Set[str]] = None,
    denied_patterns: Optional[List[str]] = None,
    project_root: Optional[Path] = None,
) -> List[Tuple[Path, str]]:
    """Walk ingestion directories and return discoverable files.

    Returns a list of ``(absolute_path, relative_path)`` tuples where
    ``relative_path`` is the path relative to *project_root* (used as the
    ``source_path`` when indexing).

    Files are sorted alphabetically for deterministic ordering.
    """
    ingest_dirs = ingest_dirs or INGESTION_DIRS
    allowed_extensions = allowed_extensions or ALLOWED_EXTENSIONS
    denied_patterns = denied_patterns or DENIED_PATTERNS
    project_root = project_root or BASE_DIR

    files: List[Tuple[Path, str]] = []
    for dir_rel in ingest_dirs:
        dir_abs = (project_root / dir_rel).resolve()
        if not dir_abs.exists():
            logger.warning("Ingestion directory not found, skipping: %s", dir_abs)
            continue
        if not dir_abs.is_dir():
            logger.warning("Path is not a directory, skipping: %s", dir_abs)
            continue

        for file_path in sorted(dir_abs.rglob("*")):
            if not file_path.is_file():
                continue

            # Filter by allowed extension
            if file_path.suffix.lower() not in allowed_extensions:
                continue

            # Compute relative path for indexing and pattern-matching
            try:
                rel_path = str(file_path.relative_to(project_root))
            except ValueError:
                continue  # outside project root — skip

            # Skip files matching denied patterns
            if _matches_denied(rel_path, denied_patterns):
                continue

            # Skip hidden files and directories
            if any(part.startswith(".") for part in file_path.parts):
                continue

            files.append((file_path, rel_path))

    return files


# ─── Incremental Mode Helpers ────────────────────────────────────────────────


def _load_indexed_paths(db_path: str) -> Dict[str, str]:
    """Query *doc_chunks* for every source path and its latest *updated_at*.

    Returns a dict mapping ``source_path → updated_at`` (ISO-8601 datetime
    string).  Returns an empty dict if the database file does not exist or
    the table has not been created yet.
    """
    if not os.path.isfile(db_path):
        return {}

    import sqlite3

    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            """
            SELECT source_path, MAX(updated_at) AS updated_at
            FROM doc_chunks
            GROUP BY source_path
            """
        )
        result: Dict[str, str] = {
            row["source_path"]: row["updated_at"] for row in cursor.fetchall()
        }
        conn.close()
        return result
    except (sqlite3.OperationalError, sqlite3.DatabaseError) as exc:
        logger.warning("Cannot query index for incremental check: %s", exc)
        return {}


def _is_stale(rel_path: str, mtime: float, indexed: Dict[str, str]) -> bool:
    """Determine if a file needs re-indexing.

    Returns ``True`` if:
    - The file is not yet in the index (new file).
    - The file's modification time is newer than its last index *updated_at*.
    """
    indexed_ts = indexed.get(rel_path)
    if indexed_ts is None:
        return True  # not indexed yet

    try:
        indexed_dt = datetime.fromisoformat(indexed_ts)
        # DB stores UTC timestamps via SQLite's datetime('now');
        # ensure we parse as UTC to avoid local-timezone skew.
        if indexed_dt.tzinfo is None:
            indexed_dt = indexed_dt.replace(tzinfo=timezone.utc)
        indexed_mtime = indexed_dt.timestamp()
    except (ValueError, TypeError):
        return True  # unparseable timestamp → re-index to be safe

    return mtime > indexed_mtime


# ─── Status File Management ───────────────────────────────────────────────────


def _read_status_file() -> Optional[IngestStatusFile]:
    """Read the on-disk status file, returning ``None`` if missing or corrupt."""
    try:
        with open(STATUS_FILE, "r") as f:
            data = json.load(f)
        return IngestStatusFile(**data)
    except (FileNotFoundError, json.JSONDecodeError, TypeError) as exc:
        logger.debug("No valid status file found: %s", exc)
        return None


def _write_status_file(status: IngestStatusFile) -> None:
    """Write the status file atomically (write to temp, rename)."""
    # Ensure parent directory exists
    Path(STATUS_FILE).parent.mkdir(parents=True, exist_ok=True)

    fd, tmp_path = tempfile.mkstemp(
        suffix=".json",
        prefix="rag_ingest_status_",
        dir=str(Path(STATUS_FILE).parent),
    )
    try:
        with os.fdopen(fd, "w") as f:
            f.write(status.model_dump_json(indent=2, by_alias=False))
        os.replace(tmp_path, STATUS_FILE)
    except Exception:
        # Clean up temp file on failure
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


# ─── Liveness: a record says who owns the job and when it last proved it was alive ───────────────
#
# `is_running()` used to be "the status file says running", and nothing cleared that word when the
# process writing it died — a cancelled task, a crash, or (measured, twice) uvicorn's `--reload`
# taking the backend down mid-ingest. The record then answered `409 An ingest job is already running`
# for ever, with no cancel and no reset anywhere in the UI; editing the JSON by hand was the only way
# out. Liveness is now the three facts the record itself carries: the word, the pid, and a heartbeat.
HEARTBEAT_STALE_S = 120.0  # a job silent for longer than this is not doing anything
HEARTBEAT_WRITE_S = 1.0  # at most one record write a second, however fast the chunks come


def _active_seconds_since(started_monotonic: float) -> float:
    """How long the job has actually WORKED — the clock stops when the machine sleeps.

    `time.monotonic()` is CLOCK_MONOTONIC on Linux, which does not advance across a suspend; a
    `datetime.now()` delta does. Measured on the first full run: an 11.3 h suspend turned 8.7 h of work
    into a reported 19.99 h and a `s_per_chunk` of 15.20 instead of 6.62 — and that rate is what every
    later estimate is priced from.
    """
    return time.monotonic() - started_monotonic


def _pid_is_alive(pid: Optional[int]) -> bool:
    """Whether a pid names a process that is still DOING something.

    A zombie is not doing anything: it has exited and is waiting to be reaped. `os.kill(pid, 0)`
    answers "yes" for one — measured, a cancelled child read as alive until its parent reaped it —
    so the state letter from `/proc` settles it.
    """
    if not pid:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # it exists; it is only not ours to signal
    except OSError:
        return False
    try:
        with open(f"/proc/{pid}/stat", "r", encoding="utf-8") as stat:
            # `pid (comm) S ...` — comm may contain spaces and parentheses, so split on the LAST ')'
            state = stat.read().rsplit(")", 1)[1].split()[0]
        if state == "Z":
            return False
    except (FileNotFoundError, IndexError, OSError):
        pass
    return True


def _job_is_live(status: Optional[IngestStatusFile], *, now: Optional[datetime] = None) -> bool:
    """A job is running only while its owner is alive AND has been heard from recently.

    The heartbeat carries the age; the pid carries the ownership. Either alone is not enough — a pid
    can be reused by an unrelated process, and a heartbeat can be fresh in a file nobody is writing.
    """
    if status is None or status.status != "running":
        return False
    if not _pid_is_alive(status.pid):
        return False
    heartbeat = status.heartbeat_at or status.started_at
    age = ((now or datetime.now(timezone.utc)) - heartbeat).total_seconds()
    return age <= HEARTBEAT_STALE_S


# ─── RagIngestService ─────────────────────────────────────────────────────────


def declared_index_width(db_path: "str | Path") -> Optional[int]:
    """The width the index's vec table was CREATED at — read from the INDEX, never from a model.

    `DocVectorStore.init_db` declares the table from the resolved dims with ``IF NOT EXISTS``, so an
    existing table keeps the width it was born with. Two surfaces need to know: `/rag/status` reports
    it, and the capability write compares it with the model being saved (`configuration_note`). Reading
    ``sqlite_master`` is a plain text query — it needs no vec extension and creates nothing.
    """
    path = Path(db_path)
    if not path.is_file():
        return None
    try:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            row = conn.execute("SELECT sql FROM sqlite_master WHERE name = 'vec_docs'").fetchone()
        finally:
            conn.close()
    except sqlite3.Error as exc:
        logger.warning("could not read the index's declared width: %s", exc)
        return None
    return declared_width_of(row[0] if row else None)


class RagIngestService:
    """Orchestrates RAG ingestion jobs with progress tracking.

    This is a stateless service class; all state is persisted in the JSON
    status file at ``data/rag_ingest_status.json``.
    """

    # ── Status Queries (class methods — no instance needed) ──────────────

    @classmethod
    def get_status(cls) -> Optional[IngestStatusFile]:
        """Return the current job status, or ``None`` if no job has run yet."""
        return _read_status_file()

    @classmethod
    def is_running(cls) -> bool:
        """Whether an ingest job is running — the word, the pid AND a fresh heartbeat (see above)."""
        return _job_is_live(_read_status_file())

    @classmethod
    def get_index_health(
        cls,
        config: SystemManagerConfig,
        embedding: EmbeddingService,
        running: Optional[EmbeddingService] = None,
    ) -> RagStatusResponse:
        """Query the vector index and return health statistics.

        Args:
            config: System manager config, for ``doc_index_path``.
            embedding: the resolved embedding service — the address the ingest dials, the model it
                embeds with, and (through the model) the width of the vectors already in the index.
                The caller resolves it (the `embeddings` capability); this method REPORTS it, and an
                unresolved service is reported as such rather than completed with a default.
            running: what the stores IN THIS PROCESS were built with, or None when none has been built
                yet. Passed in so the response can say when the configuration and the running process
                disagree (`configuration_note`) instead of reporting a model the process is not using.

        Returns:
            A ``RagStatusResponse`` with index stats and configuration.
        """
        # THE INDEX'S PATH COMES FROM THE ONE LOCATOR — the same resolution the ingest uses
        # (`:433` below), and that both search routes, `doc_reader` and the registry all read.
        #
        # This method used to join a RELATIVE `config.doc_index_path` onto `data_dir`, so the default
        # `data/system_docs_vector.db` resolved to `<install>/data/data/system_docs_vector.db` — a file
        # that never exists. An install WITH an index was therefore reported as an empty one: zero
        # documents, zero chunks, size 0 (measured 2026-10-12 against a 55 MB index). Found while
        # landing option C of the embedding-configuration issue, in this same function.
        #
        # An absolute path in the config is still honoured as given.
        _idx = Path(config.doc_index_path)
        db_path = str(_idx if _idx.is_absolute() else Paths.rag_index_path)
        db_size = 0
        doc_count = 0
        chunk_count = 0
        index_width: Optional[int] = None
        last_indexed: Optional[datetime] = None

        # Try to query the database
        if os.path.isfile(db_path):
            import sqlite3

            try:
                conn = sqlite3.connect(db_path)
                conn.row_factory = sqlite3.Row

                # Count distinct source paths (documents)
                cursor = conn.execute(
                    "SELECT COUNT(DISTINCT source_path) AS cnt FROM doc_chunks"
                )
                doc_count = cursor.fetchone()["cnt"] or 0

                # Count total chunks
                cursor = conn.execute("SELECT COUNT(*) AS cnt FROM doc_chunks")
                chunk_count = cursor.fetchone()["cnt"] or 0

                # Most recent update
                cursor = conn.execute(
                    "SELECT MAX(updated_at) AS max_ts FROM doc_chunks"
                )
                row = cursor.fetchone()
                if row and row["max_ts"]:
                    ts = row["max_ts"]
                    try:
                        last_indexed = datetime.fromisoformat(ts)
                    except (ValueError, TypeError):
                        pass

                # THE INDEX'S OWN WIDTH, read from the table it was CREATED as. `init_db` declares the
                # vec table from the resolved dims with IF NOT EXISTS, so an existing table keeps its
                # original width: after a model change of a different width the index and the model
                # disagree, and the note below says so. (The read itself lives in
                # `declared_index_width`, because the capability write needs the same number.)
                index_width = declared_index_width(db_path)

                conn.close()

                db_size = os.path.getsize(db_path)
            except Exception as exc:
                logger.warning("Failed to query doc index health: %s", exc)

        # THE ADDRESS, THE MODEL AND THE DIMS ARE RESOLVED, NOT DEFAULTED (2026-10-10, the
        # service-literals arc — the address half, then its model half). These lines used to be
        # `getattr(config, "ollama_base_url", "http://localhost:11434")` and
        # `config.embedding_model` / `config.embedding_dimensions` — against a field
        # `SystemManagerConfig` does not have, so the address literal was ALWAYS the live value, and
        # the model/dims were two more copies of one fact. The router resolves the `embeddings`
        # capability and passes the one answer in; `None` halves are reported as null.
        return RagStatusResponse(
            indexed_documents=doc_count,
            total_chunks=chunk_count,
            last_indexed=last_indexed,
            database_path=config.doc_index_path,
            database_size_bytes=db_size,
            config=RagHealthConfig(
                ingestion_dirs=list(INGESTION_DIRS),
                embedding_model=embedding.model,
                index_width=index_width,
                running_model=running.model if running else None,
                running_address=running.address if running else None,
                note=configuration_note(embedding, index_width),
                ollama_base_url=embedding.address,
            ),
        )

    # ── Instance Methods ─────────────────────────────────────────────────

    def __init__(self) -> None:
        self._project_root: Path = BASE_DIR

    async def run(
        self,
        mode: str,
        index_type: str = "docs",
        config: Optional[SystemManagerConfig] = None,
        embedding: Optional[EmbeddingService] = None,
        dirs: Optional[Sequence[str]] = None,
        job_id: Optional[str] = None,
    ) -> None:
        """Execute the ingestion pipeline.

        Args:
            mode: ``"incremental"``, ``"full"``, ``"force-reingest"`` or ``"heal"``. ``heal`` re-indexes
                only the documents the index disagrees with (a skipped chunk, a chunker change, an edit
                whose mtime did not move) — the repair that does not cost a whole corpus.
            index_type: Which index to rebuild (currently only ``"docs"``).
            config: System manager config. If ``None``, uses code-level defaults.
            embedding: the resolved embedding service (the `embeddings` capability). Required: an
                ingest without an address, a model and a width would write vectors nobody can read.
            dirs: which ingestion roots to walk. ``None`` means the code's own six (`INGESTION_DIRS`);
                the run config passes a subset, and the record keeps what was asked for.
            job_id: the id the caller already announced (the API writes the record before spawning a
                child, so both sides must agree on it).

        One implementation, two callers: the API spawns a child process (`ingest_cli`) that calls this,
        and the tests call it directly. It owns the record for the whole run — heartbeat included — and
        writes the final status (``completed``, ``failed`` or ``cancelled``).
        """
        # ── Resolve configuration ─────────────────────────────────────────
        if config is None:
            config = SystemManagerConfig.defaults()

        # THE ADDRESS, THE MODEL AND THE DIMS ARRIVE TOGETHER (2026-10-10, the service-literals arc's
        # model half): the router resolves the `embeddings` capability and passes the one answer in.
        # The address alone was the previous rung's guard; the model and the dims are the same class
        # of fact, so anything less than all three STOPS here and says which half is missing (the
        # router refuses up front with a 503; this is the guard for a direct caller).
        if embedding is None or not embedding.resolved:
            raise RuntimeError((embedding or EmbeddingService()).report())
        # PHASE-4 (2026-08-18): the index path resolves through the
        # locator — the config override still wins when set (tests,
        # custom installs), else the canonical Paths entry.
        doc_index_rel = config.doc_index_path
        doc_index_abs = str(
            Path(doc_index_rel).resolve()
            if doc_index_rel and os.path.isabs(doc_index_rel)
            else Paths.rag_index_path
        )

        dirs = list(dirs) if dirs is not None else list(INGESTION_DIRS)
        job_id = job_id or f"rag-ingest-{int(time.time())}"
        started_at = datetime.now(timezone.utc)
        # ACTIVE TIME, NOT WALL CLOCK (2026-11-27). `time.monotonic()` on Linux is CLOCK_MONOTONIC,
        # which STOPS while the machine is suspended — so a laptop that sleeps mid-run does not inflate
        # the run's rate. Measured before this: a 11.3 h suspend made a 8.7 h run report 19.99 h and
        # `s_per_chunk` 15.20 instead of 6.62, and that rate is what every later estimate is priced from.
        started_mono = time.monotonic()
        last_write = 0.0

        def _active_seconds() -> float:
            return _active_seconds_since(started_mono)

        # Initialise progress
        progress = IngestProgress.model_construct()
        status = IngestStatusFile(
            job_id=job_id,
            status="running",
            mode=mode,
            index_type=index_type,
            started_at=started_at,
            dirs=dirs,
            # THE OWNER IS WRITTEN DOWN. For a child process that is the child; for an in-process run
            # it is this process — and either way a reader can ask whether it still exists.
            pid=os.getpid(),
            heartbeat_at=started_at,
            progress=progress,
        )

        def _heartbeat(force: bool = False) -> None:
            """Prove the job is alive, and carry the progress with it — at most once a second.

            Called per CHUNK (that is what makes a card move during a six-minute document); the
            throttle keeps a fast box from rewriting the file ten times a second.
            """
            nonlocal last_write
            now = time.monotonic()
            if not force and now - last_write < HEARTBEAT_WRITE_S:
                return
            last_write = now
            status.heartbeat_at = datetime.now(timezone.utc)
            progress.elapsed_seconds = _active_seconds()
            status.progress = progress
            _write_status_file(status)

        def _on_chunk() -> None:
            progress.chunks_done += 1
            _heartbeat()

        _write_status_file(status)

        # ── File discovery ────────────────────────────────────────────────
        try:
            discovered = discover_files(ingest_dirs=dirs, project_root=self._project_root)
        except Exception as exc:
            logger.error("File discovery failed: %s", exc)
            status.status = "failed"
            status.error = f"File discovery failed: {exc}"
            status.completed_at = datetime.now(timezone.utc)
            _write_status_file(status)
            return

        progress.files_discovered = len(discovered)

        # Capture full set before incremental filtering so stale cleanup
        # can distinguish uptodate files from missing files.
        all_discovered_paths: Set[str] = {rel_path for _, rel_path in discovered}

        if not discovered:
            logger.info("No files discovered for ingestion.")
            status.status = "completed"
            status.completed_at = datetime.now(timezone.utc)
            progress.elapsed_seconds = _active_seconds()
            status.progress = progress
            status.result = IngestResult(
                files_discovered=0,
                files_processed=0,
                files_failed=0,
                total_chunks=0,
                stale_removed=0,
                elapsed_seconds=progress.elapsed_seconds,
            )
            _write_status_file(status)
            return

        # ── Incremental filtering ─────────────────────────────────────────
        if mode == "incremental":
            indexed_paths = _load_indexed_paths(doc_index_abs)
            filtered: List[Tuple[Path, str]] = []
            for abs_path, rel_path in discovered:
                mtime = abs_path.stat().st_mtime
                if _is_stale(rel_path, mtime, indexed_paths):
                    filtered.append((abs_path, rel_path))
                # Files that are up-to-date are simply skipped
            discovered = filtered

            if not discovered:
                logger.info("All %d files are up to date.", progress.files_discovered)
                status.status = "completed"
                status.completed_at = datetime.now(timezone.utc)
                progress.elapsed_seconds = _active_seconds()
                status.progress = progress
                status.result = IngestResult(
                    files_discovered=progress.files_discovered,
                    files_processed=0,
                    files_failed=0,
                    total_chunks=0,
                    stale_removed=0,
                    elapsed_seconds=progress.elapsed_seconds,
                )
                _write_status_file(status)
                return

        # ── Initialise DocVectorStore ─────────────────────────────────────
        # NOTE: Lazy import to avoid circular import via
        # builtin/__init__.py → config_inspector → stream_service → router.
        from app.domain.tools.builtin.doc_vector_store import DocVectorStore  # noqa: PLC0415

        try:
            store = DocVectorStore.get_instance(
                db_path=doc_index_abs,
                embedding=embedding,
                batch_size=config.embedding_batch_size,
            )
            store.init_db()
        except Exception as exc:
            logger.error("DocVectorStore initialisation failed: %s", exc)
            status.status = "failed"
            status.error = f"Vector store initialisation failed: {exc}"
            status.completed_at = datetime.now(timezone.utc)
            _write_status_file(status)
            return

        # ── Heal: only the documents the index does not agree with ───────
        # A skipped chunk is invisible everywhere else: the document is "processed", `files_failed` is 0,
        # and `incremental` never revisits it (its mtime did not move). This compares what the index
        # HOLDS against what the current chunker WOULD produce, and re-indexes the difference.
        if mode == "heal":
            from app.domain.tools.builtin.doc_vector_store import chunk_document  # noqa: PLC0415

            indexed_counts = store.document_chunk_counts()
            differing: List[Tuple[Path, str]] = []
            for abs_path, rel_path in discovered:
                try:
                    content = abs_path.read_text(encoding="utf-8")
                except OSError as exc:
                    logger.warning("heal: cannot read %s: %s", rel_path, exc)
                    continue
                expected = len(chunk_document(content, rel_path, store.max_embed_chars))
                stored = indexed_counts.get(rel_path, 0)
                if stored != expected:
                    logger.info(
                        "heal: %s holds %d of %d chunk(s) — re-indexing", rel_path, stored, expected
                    )
                    differing.append((abs_path, rel_path))
            discovered = differing
            progress.files_discovered = len(differing)
            progress.files_processed = 0
            progress.total_chunks = 0

            if not discovered:
                logger.info("heal: the index agrees with the chunker for all %d file(s)", len(indexed_counts))
                status.status = "completed"
                status.completed_at = datetime.now(timezone.utc)
                progress.elapsed_seconds = _active_seconds()
                status.progress = progress
                status.result = IngestResult(
                    files_discovered=progress.files_discovered,
                    files_processed=0,
                    files_failed=0,
                    total_chunks=0,
                    stale_removed=0,
                    elapsed_seconds=progress.elapsed_seconds,
                )
                _write_status_file(status)
                return

        # ── Ingestion loop ────────────────────────────────────────────────
        total = len(discovered)
        logger.info("Ingesting %d file(s) ...", total)

        for abs_path, rel_path in discovered:
            try:
                content = abs_path.read_text(encoding="utf-8")
                if not content.strip():
                    logger.debug("Skipping empty file: %s", rel_path)
                    continue

                progress.current_file = rel_path
                _heartbeat(force=True)

                # OFF THE EVENT LOOP (2026-11-26). `index_document` is one blocking HTTP call per
                # chunk plus sqlite writes — 16 seconds for a full-size chunk on a CPU-only box,
                # measured. Called directly from this coroutine it held the loop for the whole file,
                # so `/api/v1/health` timed out and even the RAG page's own status poll went
                # unanswered while a job ran. A worker thread keeps the app responsive; the store's
                # connection is opened `check_same_thread=False` for exactly this (see its
                # `_write_lock`). `on_chunk` is the heartbeat's other half: the record moves while a
                # long document is being embedded, not only when it commits.
                n_chunks = await asyncio.to_thread(
                    store.index_document, rel_path, content, _on_chunk
                )
                progress.total_chunks += n_chunks
                progress.files_processed += 1

                logger.debug(
                    "Indexed %s → %d chunk(s) (%d/%d)",
                    rel_path, n_chunks, progress.files_processed, total,
                )

            except Exception as exc:
                progress.files_failed += 1
                logger.error("Failed to ingest %s: %s", rel_path, exc)

            # Update progress after every file, and prove the job is alive doing it
            progress.current_file = ""
            progress.elapsed_seconds = _active_seconds()
            status.progress = progress
            _heartbeat(force=True)

            # Let the loop run whatever else is waiting (the status poll, a chat turn) between files.
            await asyncio.sleep(0)

        # ── Stale document cleanup ────────────────────────────────────────
        stale_removed = 0
        try:
            # THE ROOTS ARE PART OF THE QUESTION (2026-11-26): a run given two roots must not sweep
            # the other four out of the index, which is exactly what a narrowed run used to do.
            stale_removed = await asyncio.to_thread(
                store.remove_stale_documents, all_discovered_paths, dirs
            )
            if stale_removed:
                logger.info("Removed %d stale chunk(s)", stale_removed)
        except Exception as exc:
            logger.error("Stale-document cleanup failed: %s", exc)

        # ── Regenerate doc index ─────────────────────────────────────────
        try:
            from app.domain.tools.builtin.doc_vector_store import _rebuild_doc_index_json  # noqa: PLC0415

            await asyncio.to_thread(_rebuild_doc_index_json, doc_index_abs, self._project_root)
        except Exception as exc:
            logger.error("Failed to regenerate doc index: %s", exc)

        # ── Final status ──────────────────────────────────────────────────
        elapsed = _active_seconds()
        status.status = "completed"
        status.completed_at = datetime.now(timezone.utc)
        status.progress = None  # clear progress in favour of result
        status.result = IngestResult(
            files_discovered=progress.files_discovered,
            files_processed=progress.files_processed,
            files_failed=progress.files_failed,
            total_chunks=progress.total_chunks,
            stale_removed=stale_removed,
            elapsed_seconds=elapsed,
            # THE RATE IS A MEASUREMENT, NOT A GUESS (the Ingestables tab prices a run with it).
            s_per_chunk=(elapsed / progress.total_chunks) if progress.total_chunks else None,
        )
        _write_status_file(status)

        logger.info(
            "Ingest complete: %d processed, %d failed, %d chunks, %d stale removed (%.1fs)",
            status.result.files_processed,
            status.result.files_failed,
            status.result.total_chunks,
            status.result.stale_removed,
            elapsed,
        )
