#!/bin/bash
# =============================================================================
# Cogitate - Development Environment Manager
# =============================================================================
# Manages backend and frontend services with proper signal handling,
# crash detection, and logging.
#
# Usage:
#   ./cogitate.sh install   - Install the toolchain and dependencies (first run)
#   ./cogitate.sh start     - Start all services
#   ./cogitate.sh stop      - Stop all services
#   ./cogitate.sh restart   - Restart all services
#   ./cogitate.sh status    - Show service status
#   ./cogitate.sh verify    - Check the install can actually answer (readiness)
#   ./cogitate.sh logs      - Show recent logs
#   ./cogitate.sh help      - Show this help
# =============================================================================

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend"

PID_DIR="$SCRIPT_DIR/.pids"
LOG_DIR="$SCRIPT_DIR/logs"

BACKEND_PID_FILE="$PID_DIR/backend.pid"
FRONTEND_PID_FILE="$PID_DIR/frontend.pid"

# Log files — consolidated under backend/logs/ so all backend output
# (Python logging + uvicorn stdout/stderr) lives in the same directory.
BACKEND_LOG="$BACKEND_DIR/logs/console.log"
FRONTEND_LOG="$LOG_DIR/frontend_startup.log"

# ── PORTS (2026-09-15) ───────────────────────────────────────────────────────
# The defaults, and the ONE place to change them. Both are env-overridable so a
# second instance can run beside the first:
#
#     COGITATE_BACKEND_PORT=8100 COGITATE_FRONTEND_PORT=5273 ./cogitate.sh start
#
# Everything downstream derives from these — the bind, the health checks, the
# stop path, and (exported) the frontend's dev server and its API proxy. Nothing
# else in this script may hardcode a port.
BACKEND_PORT="${COGITATE_BACKEND_PORT:-8000}"
FRONTEND_PORT="${COGITATE_FRONTEND_PORT:-5173}"

# Exported so the frontend's vite config and the backend's CORS default agree
# with what the launcher actually bound. Without this the proxy would still aim
# at 8000 while the backend listened on 8100 — a silent, confusing failure.
export COGITATE_BACKEND_PORT="$BACKEND_PORT"
export COGITATE_FRONTEND_PORT="$FRONTEND_PORT"

BACKEND_URL="http://localhost:${BACKEND_PORT}"
FRONTEND_URL="http://localhost:${FRONTEND_PORT}"

# ── THE FRONTEND MODE (2026-09-17) ──────────────────────────────────────────
# Which build the frontend serves. Two modes — and THE PORT IS NOT PART OF THE
# DIFFERENCE, on purpose:
#
#   development — the unbundled dev server (hot reload, StrictMode, jsxDEV)
#   production  — the built bundle, served over HTTP
#
# WHY ONE PORT. The app's state lives in ORIGIN-SCOPED browser storage: the auth
# token, five persisted zustand stores (settings, message history, prompt
# history) and the cross-tab BroadcastChannel all key off scheme+host+PORT. A
# production server on a second port would log the user out, empty their
# history, and sever the very channel that coordinates the tabs through the
# switch — so the mode changes what is served, never where.
#
# The mode PERSISTS in $FRONTEND_MODE_FILE so a `restart`, or a stop/start
# round-trip, comes back in the mode the user chose instead of silently
# reverting to development.
FRONTEND_MODE_FILE="$PID_DIR/frontend.mode"
FRONTEND_MODE="development"
if [ -f "$FRONTEND_MODE_FILE" ]; then
    _saved_mode=$(tr -d '[:space:]' < "$FRONTEND_MODE_FILE" 2>/dev/null)
    case "$_saved_mode" in
        development|production) FRONTEND_MODE="$_saved_mode" ;;
    esac
fi

# Exported so the supervisor inherits it — it reads the mode ONCE, at launch.
export COGITATE_FRONTEND_MODE="$FRONTEND_MODE"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# =============================================================================
# Helper Functions
# =============================================================================

# ---------------------------------------------------------------------------
# THE LOG CAP (2026-09-12, the 162 MB console.log).
#
# `console.log` and `logs/vite.log` are not managed logs — they are raw
# redirect captures, so nothing rotates them and nothing caps them. During the
# 2026-09-11 flood console.log reached 162 MB, and the log PAGE could not even
# see it (it reads the managed frontend.log/app.log only), so the UI reported
# calm while the file that broke things grew behind it.
#
# Rotation happens at START, deliberately: both files are held open by a shell
# redirect while the app runs, so truncating a live one leaves a sparse hole
# and the writer carries on from its old offset. At start nothing holds them.
#
# One prior generation is kept, gzipped — enough to inspect a crash — and the
# rotation is announced, because a silent cap is how you lose the evidence you
# needed. Tune the ceiling here; 10 MB is generous for a dev log.
# ---------------------------------------------------------------------------
LOG_CAP_MB=10
LOG_CAP_BYTES=$((LOG_CAP_MB * 1024 * 1024))

rotate_log() {
    local f="$1"
    [ -f "$f" ] || return 0
    local size
    size=$(stat -c%s "$f" 2>/dev/null || echo 0)
    if [ "$size" -lt "$LOG_CAP_BYTES" ]; then
        return 0
    fi
    local mb=$((size / 1024 / 1024))
    # Move the live file aside, keep ONE prior generation gzipped, start fresh.
    mv -f "$f" "$f.1" 2>/dev/null || true
    if gzip -f "$f.1" 2>/dev/null; then
        : > "$f"
        log_warning "Rotated $(basename "$f") (${mb} MB) -> $(basename "$f").1.gz"
    else
        : > "$f"
        log_warning "Rotated $(basename "$f") (${mb} MB) -> $(basename "$f").1"
    fi
}

rotate_logs() {
    rotate_log "$BACKEND_LOG"
    rotate_log "$LOG_DIR/vite.log"
}

# Rotate ONLY on a clean start. `cmd_start` is also reachable while the app is
# up (it then reports "already running" and leaves it alone) — and rotating a
# live capture is exactly what this is meant to avoid. Say so rather than
# skipping silently. A long-running session can still grow a capture; the floor
# on the frontend logger (2026-09-11) removed the growth that caused 162 MB,
# and the supervisor caps its own log between restarts.
rotate_logs_if_stopped() {
    local bp=$(get_pid "$BACKEND_PID_FILE")
    local fp=$(get_pid "$FRONTEND_PID_FILE")
    if is_process_running "$bp" || is_process_running "$fp"; then
        log_info "Log rotation skipped — the app is running (it rotates on a clean start)"
        return 0
    fi
    rotate_logs
}

log_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

log_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

log_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

log_error() {
    echo -e "${RED}❌ $1${NC}"
}

# Check if a process is running
is_process_running() {
    local pid=$1
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
        return 0
    fi
    return 1
}

# Get PID from file
get_pid() {
    local pid_file=$1
    if [ -f "$pid_file" ]; then
        cat "$pid_file"
    fi
}

# Save PID to file
save_pid() {
    local pid_file=$1
    local pid=$2
    echo "$pid" > "$pid_file"
}

# Clean PID file
clean_pid() {
    local pid_file=$1
    rm -f "$pid_file"
}

# Wait for service to be ready
#
# PID-AWARE (2026-12-09). A cold first boot creates the whole schema before the app can answer: measured
# 5 s on the SSD and 48 s on a spinning disk, against the 30 s window this used to allow. So the launcher
# printed "❌ Backend: FAILED" and exited non-zero for an install that came up seconds later — the first
# thing a new user sees, and wrong. The window is generous now, and what makes a generous window safe is
# LIVENESS: a process that has exited will never answer, so it fails immediately instead of burning the
# whole timeout and blaming the service for a crash that already happened.
wait_for_service() {
    local url=$1
    local name=$2
    local max_attempts=${3:-30}
    local pid=${4:-}
    local attempt=1

    log_info "Waiting for $name to be ready (up to ${max_attempts}s)..."

    while [ $attempt -le $max_attempts ]; do
        # -f: "ready" means the health route ANSWERED, not that something is listening on the port — the
        #     first version of this probe accepted a 404 from an unrelated server as a healthy backend.
        # -m 2: a probe with no timeout hangs on a listener that accepts and never replies, which defeats
        #     the liveness check below.
        if curl -sf -m 2 "$url" > /dev/null 2>&1; then
            log_success "$name is ready (attempt $attempt)"
            return 0
        fi
        # One second of grace, then a missing process is the answer.
        if [ -n "$pid" ] && [ "$attempt" -gt 1 ] && ! is_process_running "$pid"; then
            log_error "$name exited before answering (PID $pid was gone after ${attempt}s)"
            return 1
        fi
        sleep 1
        attempt=$((attempt + 1))
    done

    log_error "$name did not answer within ${max_attempts}s"
    return 1
}

# =============================================================================
# Service Management Functions
# =============================================================================

start_backend() {
    log_info "Starting backend server..."
    
    # Check if already running
    local existing_pid=$(get_pid "$BACKEND_PID_FILE")
    if is_process_running "$existing_pid"; then
        log_warning "Backend already running (PID: $existing_pid)"
        return 0
    fi
    
    # Clean old PID file
    clean_pid "$BACKEND_PID_FILE"
    
    # Start backend with setsid (prevents signal death)
    # Note: Using --log-level to let our app handle logging configuration
    # --reload enables hot-reload for code changes (prevents stale code issues)
    # THE 2026-09-01 REFRESH: the project venv (uv-era -> the .venv's
    # python3) + the env-unsets (CORS_ORIGINS breaks pydantic; the
    # sweep/inbox delays the runtime needs).
    #
    # PATH is SET, never inherited. The app resolves two external binaries by
    # name — `hermes` for Exa's runtime and `edge-tts` for speech — and both
    # live in ~/.local/bin, which a non-login start (SSH, a supervisor, cron)
    # does not carry. Inherited, the same install read Exa's runtime `ok` from
    # a terminal and `optional` over SSH, and could not spawn it either.
    cd "$BACKEND_DIR"
    setsid env -u CORS_ORIGINS \
        PATH="$HOME/.local/bin:$PATH" \
        INBOX_PROCESSOR_INTERVAL_SECONDS=20 SYSTEM_SWEEP_DELAY_SECONDS=15 \
        ../.venv/bin/python3 -m uvicorn app.main:app \
        --host 0.0.0.0 \
        --port "$BACKEND_PORT" \
        --log-level info \
        --timeout-graceful-shutdown 15 \
        --reload \
        > "$BACKEND_LOG" 2>&1 &
    
    local new_pid=$!
    save_pid "$BACKEND_PID_FILE" "$new_pid"
    
    # Wait for startup — 180 s because a COLD database builds the whole schema first (measured 48 s on a
    # spinning disk); the pid check keeps that generous window from costing anything when it really died.
    if wait_for_service "$BACKEND_URL/api/v1/health" "Backend" 180 "$new_pid"; then
        log_success "Backend started (PID: $new_pid)"
        return 0
    else
        log_error "Backend failed to start. Check logs:"
        tail -20 "$BACKEND_LOG"
        clean_pid "$BACKEND_PID_FILE"
        return 1
    fi
}

start_frontend() {
    log_info "Starting frontend server..."
    
    # Check if already running
    local existing_pid=$(get_pid "$FRONTEND_PID_FILE")
    if is_process_running "$existing_pid"; then
        log_warning "Frontend already running (PID: $existing_pid)"
        return 0
    fi
    
    # Clean old PID file
    clean_pid "$FRONTEND_PID_FILE"
    
    # Start frontend with setsid (CRITICAL: prevents SIGTERM death)
    # THE 2026-09-01 REFRESH: the VITE SUPERVISOR (the recurring-
    # death dig) — the wrapper logs the exit evidence + auto-
    # restarts; the evidence lands in logs/vite.log.
    setsid bash "$SCRIPT_DIR/scripts/dev/vite-supervisor.sh" > "$FRONTEND_LOG" 2>&1 &
    
    local new_pid=$!
    save_pid "$FRONTEND_PID_FILE" "$new_pid"
    
    # Wait for startup — a cold `vite` optimises dependencies on first run, which outlasts 15 s on a fresh
    # box; the supervisor pid makes the longer window free when the supervisor itself has died.
    if wait_for_service "$FRONTEND_URL" "Frontend" 60 "$new_pid"; then
        log_success "Frontend started (PID: $new_pid)"
        return 0
    else
        log_error "Frontend failed to start. Check logs:"
        tail -20 "$FRONTEND_LOG"
        clean_pid "$FRONTEND_PID_FILE"
        return 1
    fi
}

# ---------------------------------------------------------------------------
# THE GROUP STOP (2026-09-12, the orphan bug).
#
# The app is started with `setsid` on purpose — so it survives a terminal
# closing, and so a stray SIGTERM to the launcher does not take the dev server
# with it. The cost, discovered the hard way: BOTH trees are signal-isolated,
# and the old stop killed only the PID recorded in the file. For the frontend
# that is the supervisor; its children (npm -> sh -> node/vite -> esbuild) were
# never touched, so `stop` printed "✅ Frontend stopped" while three processes
# kept holding 5173. Killing the recorded PID again found nothing to kill —
# which is why `pkill -f` appeared to do nothing and only `kill -9 <pid>` on
# the individual children worked.
#
# The fix is to kill the whole process GROUP (negative PID), which reaches
# every descendant the setsid tree contains. Then VERIFY, and report what
# actually happened rather than announcing success unconditionally.
# ---------------------------------------------------------------------------
stop_process_group() {
    local name="$1"
    local pid_file="$2"
    local port="$3"
    local pid=$(get_pid "$pid_file")

    if ! is_process_running "$pid"; then
        log_info "$name not running"
        clean_pid "$pid_file"
        return 0
    fi

    # The PGID leads the setsid'd tree. It is normally equal to $pid, but read
    # it rather than assume — setsid forks when it is already a group leader.
    local pgid=$(ps -o pgid= -p "$pid" 2>/dev/null | tr -d ' ')
    log_info "Stopping $name (PID: $pid, PGID: ${pgid:-?})..."

    # TERM the GROUP, not the process: the descendants are detached, so
    # signalling only $pid orphans them.
    if [ -n "$pgid" ]; then
        kill -TERM "-$pgid" 2>/dev/null || true
    else
        kill -TERM "$pid" 2>/dev/null || true
    fi

    local attempts=0
    while is_process_running "$pid" && [ $attempts -lt 10 ]; do
        sleep 1
        attempts=$((attempts + 1))
    done

    if is_process_running "$pid"; then
        log_warning "$name didn't stop gracefully, forcing..."
        if [ -n "$pgid" ]; then
            kill -9 "-$pgid" 2>/dev/null || true
        else
            kill -9 "$pid" 2>/dev/null || true
        fi
        sleep 1
    fi

    # THE VERIFY (the part that was missing): anything still in the group
    # after a group kill is a real survivor, and saying so beats a lie.
    local survivors=""
    if [ -n "$pgid" ]; then
        survivors=$(pgrep -g "$pgid" 2>/dev/null | tr '\n' ' ' || true)
    fi

    clean_pid "$pid_file"

    if [ -n "$survivors" ]; then
        log_warning "$name: survivors remain after the group kill: $survivors"
        for s in $survivors; do kill -9 "$s" 2>/dev/null || true; done
        sleep 1
    fi

    # Final word: the port, which is what actually matters — POLLED, because the
    # listening socket closes a beat AFTER the group's last process exits. An
    # instant read reports a port that is merely mid-teardown as held, and under
    # `set -e` that return 1 aborted `restart` before its start half (measured on
    # the box: stop printed, both services down, nothing restarted).
    if [ -n "$port" ] && command -v ss >/dev/null 2>&1; then
        local port_wait=0
        while ss -lptn "sport = :$port" 2>/dev/null | grep -q LISTEN; do
            if [ "$port_wait" -ge 5 ]; then
                log_warning "$name stopped, but port $port is STILL HELD"
                return 1
            fi
            sleep 1
            port_wait=$((port_wait + 1))
        done
    fi

    log_success "$name stopped"
}

stop_backend() {
    stop_process_group "Backend" "$BACKEND_PID_FILE" "$BACKEND_PORT"
}

stop_frontend() {
    stop_process_group "Frontend" "$FRONTEND_PID_FILE" "$FRONTEND_PORT"
}

# =============================================================================
# Running as a service — the foreground seam and the systemd unit
# =============================================================================
# Contract: wiki/dev-notes/lifecycle/service.md. `serve` is the ONE process a
# service manager owns (systemd, or a container's ENTRYPOINT): it forks nothing,
# keeps no PID files and runs no supervisor. It starts both halves in its own
# process group, prefixes their output (`backend: ` / `frontend: `), waits for
# both health endpoints and stays as their boss. A child that dies UNASKED is a
# failure; SIGTERM/SIGINT is the clean stop; SIGUSR1 is a commanded restart in
# place.
#
# The launcher stays the dev instrument. When a unit manages the app, `status`
# reports the unit and `stop`/`restart` SIGNAL `serve` — the PID systemd reports
# as MainPID — so the dashboard button works with no sudo, no sudoers rule and
# no polkit grant.

SERVICE_NAME="cogitate"
SERVICE_UNIT_FILE="/etc/systemd/system/${SERVICE_NAME}.service"

service_available() {
    command -v systemctl >/dev/null 2>&1 && [ -d /run/systemd/system ]
}

service_unit_installed() {
    [ -f "$SERVICE_UNIT_FILE" ]
}

service_is_active() {
    service_available || return 1
    systemctl is-active --quiet "$SERVICE_NAME" 2>/dev/null
}

service_main_pid() {
    service_available || return 1
    systemctl show -p MainPID --value "$SERVICE_NAME" 2>/dev/null | tr -d '[:space:]'
}

# Signal a process AND every descendant in the SAME SESSION — vite is a chain
# (npx -> sh -> node) and killing only the top leaves the child holding the port.
# A descendant that has LEFT the session (setsid / start_new_session) is not
# ours to kill: the dashboard's request spawns `cogitate.sh restart` detached as
# a child of the backend, and killing it mid-restart ran the launcher's own TERM
# trap -> cmd_stop -> SIGTERM back at serve (observed: the unit deactivated on a
# dashboard Restart). Session-scoped, not tree-scoped.
kill_tree() {
    local pid=$1
    local sig=${2:-TERM}
    [ -n "$pid" ] || return 0
    local sid
    sid=$(ps -o sid= -p "$pid" 2>/dev/null | tr -d ' ')
    kill_tree_in_session "$pid" "$sig" "$sid"
}

kill_tree_in_session() {
    local pid=$1
    local sig=$2
    local sid=$3
    local child
    local child_sid
    for child in $(ps -o pid= --ppid "$pid" 2>/dev/null); do
        child_sid=$(ps -o sid= -p "$child" 2>/dev/null | tr -d ' ')
        [ "$child_sid" = "$sid" ] || continue
        kill_tree_in_session "$child" "$sig" "$sid"
    done
    kill -"$sig" "$pid" 2>/dev/null || true
}

# ── SERVE ────────────────────────────────────────────────────────────────────

SERVE_BACKEND_PID=""
SERVE_FRONTEND_PID=""
SERVE_SHUTDOWN_REQUESTED=0
SERVE_RESTART_REQUESTED=0
SERVE_DEAD_CHILD=""
SERVE_DEAD_CODE=0

serve_note() {
    echo "serve: $*" >&2
}

serve_start_backend() {
    # No --reload, no setsid, no log redirect: the stream IS the log (systemd's
    # journal, or the container runtime), each line prefixed with its half.
    # PATH is SET, never inherited — hermes and edge-tts live in ~/.local/bin.
    ( cd "$BACKEND_DIR" && exec env -u CORS_ORIGINS \
        PATH="$HOME/.local/bin:$PATH" \
        INBOX_PROCESSOR_INTERVAL_SECONDS=20 SYSTEM_SWEEP_DELAY_SECONDS=15 \
        ../.venv/bin/python3 -m uvicorn app.main:app \
        --host 0.0.0.0 \
        --port "$BACKEND_PORT" \
        --log-level info \
        --timeout-graceful-shutdown 15 ) \
        > >(sed -u 's/^/backend: /') 2>&1 &
    SERVE_BACKEND_PID=$!
}

serve_start_frontend() {
    # Production pinned: the built bundle, served directly. No supervisor, no
    # mode read — .pids/frontend.mode belongs to the dev launcher.
    # --strictPort: a hidden fallback to another port would answer on an origin
    # the app's state does not live on (and the health check would pass while the
    # configured port is dead).
    ( cd "$FRONTEND_DIR" && exec npx vite preview --host 0.0.0.0 --strictPort ) \
        > >(sed -u 's/^/frontend: /') 2>&1 &
    SERVE_FRONTEND_PID=$!
}

# Wait for BOTH health endpoints — backend 180 s (a cold database builds the
# schema first), frontend 60 s — and fail AT ONCE when a child has exited: the
# generous window is never paid for a crash. Returns 0 healthy, 1 failed (a serve
# line already said why), 3 when SIGTERM arrived while waiting.
serve_wait_healthy() {
    local backend_window=$1
    local frontend_window=$2
    local backend_deadline=$((SECONDS + backend_window))
    local frontend_deadline=$((SECONDS + frontend_window))
    local backend_up=0
    local frontend_up=0

    while true; do
        if [ "$SERVE_SHUTDOWN_REQUESTED" = 1 ]; then
            return 3
        fi
        if [ "$backend_up" = 0 ] && curl -sf -m 2 "$BACKEND_URL/api/v1/health" >/dev/null 2>&1; then
            backend_up=1
            serve_note "backend is healthy on $BACKEND_URL"
        fi
        if [ "$frontend_up" = 0 ] && curl -sf -m 2 "$FRONTEND_URL" >/dev/null 2>&1; then
            frontend_up=1
            serve_note "frontend is healthy on $FRONTEND_URL"
        fi
        if [ "$backend_up" = 1 ] && [ "$frontend_up" = 1 ]; then
            return 0
        fi
        if [ "$backend_up" = 0 ] && ! is_process_running "$SERVE_BACKEND_PID"; then
            serve_note "backend exited before it answered"
            return 1
        fi
        if [ "$frontend_up" = 0 ] && ! is_process_running "$SERVE_FRONTEND_PID"; then
            serve_note "frontend exited before it answered"
            return 1
        fi
        if [ "$backend_up" = 0 ] && [ "$SECONDS" -ge "$backend_deadline" ]; then
            serve_note "backend did not answer within ${backend_window}s"
            return 1
        fi
        if [ "$frontend_up" = 0 ] && [ "$SECONDS" -ge "$frontend_deadline" ]; then
            serve_note "frontend did not answer within ${frontend_window}s"
            return 1
        fi
        sleep 1
    done
}

serve_start_children() {
    serve_start_backend
    serve_start_frontend
    serve_wait_healthy 180 60
}

# Drain both children: TERM each tree, wait up to the given seconds for the
# backend's own graceful drain (uvicorn --timeout-graceful-shutdown 15), then KILL
# what is left. Used on the signal paths and to tear down a sibling.
serve_drain_children() {
    local timeout=${1:-20}
    local pid
    local waited=0

    kill_tree "$SERVE_FRONTEND_PID" TERM
    kill_tree "$SERVE_BACKEND_PID" TERM

    while [ "$waited" -lt "$timeout" ]; do
        if ! is_process_running "$SERVE_BACKEND_PID" && ! is_process_running "$SERVE_FRONTEND_PID"; then
            break
        fi
        sleep 1
        waited=$((waited + 1))
    done

    for pid in "$SERVE_BACKEND_PID" "$SERVE_FRONTEND_PID"; do
        [ -n "$pid" ] || continue
        if is_process_running "$pid"; then
            serve_note "child $pid did not exit within ${timeout}s — killing it"
            kill_tree "$pid" KILL
        fi
        # Reap, so a code from an earlier leave is not misread later.
        wait "$pid" 2>/dev/null || true
    done

    SERVE_BACKEND_PID=""
    SERVE_FRONTEND_PID=""
}

# Are both children alive? When one has exited, reap it and record its code.
# Sets SERVE_DEAD_CHILD / SERVE_DEAD_CODE and returns 1.
serve_check_children() {
    local code=0
    if ! is_process_running "$SERVE_BACKEND_PID"; then
        wait "$SERVE_BACKEND_PID" 2>/dev/null || code=$?
        SERVE_DEAD_CHILD="backend"
        SERVE_DEAD_CODE=$code
        return 1
    fi
    if ! is_process_running "$SERVE_FRONTEND_PID"; then
        wait "$SERVE_FRONTEND_PID" 2>/dev/null || code=$?
        SERVE_DEAD_CHILD="frontend"
        SERVE_DEAD_CODE=$code
        return 1
    fi
    return 0
}

cmd_serve() {
    # ── Refusals first: nothing starts while one of these holds ───────────────
    if [ ! -f "$FRONTEND_DIR/dist/index.html" ]; then
        log_error "The production bundle is missing (frontend/dist/index.html)."
        echo "  Build it:  (cd frontend && npm run build)"
        echo "  Or:        ./cogitate.sh install-service   (builds it, then installs the unit)"
        return 1
    fi

    local bp fp
    bp=$(get_pid "$BACKEND_PID_FILE")
    fp=$(get_pid "$FRONTEND_PID_FILE")
    if is_process_running "$bp" || is_process_running "$fp"; then
        log_error "A launcher instance holds this tree (.pids) — stop it first: ./cogitate.sh stop"
        return 1
    fi

    local port
    for port in "$BACKEND_PORT" "$FRONTEND_PORT"; do
        if command -v ss >/dev/null 2>&1 && ss -lptn "sport = :$port" 2>/dev/null | grep -q LISTEN; then
            log_error "Port $port is already held — serve will not start a second instance."
            return 1
        fi
    done

    # Production pinned: no mode read, no mode switch under a service.
    export COGITATE_FRONTEND_MODE="production"

    SERVE_SHUTDOWN_REQUESTED=0
    SERVE_RESTART_REQUESTED=0
    trap 'SERVE_SHUTDOWN_REQUESTED=1' TERM INT
    trap 'SERVE_RESTART_REQUESTED=1' USR1

    serve_note "starting — production pinned, backend :$BACKEND_PORT, frontend :$FRONTEND_PORT"

    local rc=0
    serve_start_children || rc=$?
    if [ "$rc" = 3 ]; then
        serve_drain_children 5
        serve_note "stopped (SIGTERM) before startup finished"
        return 0
    fi
    if [ "$rc" != 0 ]; then
        serve_drain_children 5
        serve_note "startup failed — exiting non-zero so the service manager restarts it"
        return 1
    fi
    serve_note "up — $FRONTEND_URL"

    # ── The boss loop ────────────────────────────────────────────────────────
    while true; do
        if [ "$SERVE_SHUTDOWN_REQUESTED" = 1 ]; then
            serve_note "stopping (SIGTERM) — draining both children"
            serve_drain_children
            serve_note "stopped"
            return 0
        fi

        if [ "$SERVE_RESTART_REQUESTED" = 1 ]; then
            SERVE_RESTART_REQUESTED=0
            serve_note "commanded restart (SIGUSR1) — draining both children, relaunching in place"
            serve_drain_children
            if [ "$SERVE_SHUTDOWN_REQUESTED" = 1 ]; then
                serve_note "stopped (SIGTERM) during a commanded restart"
                return 0
            fi
            rc=0
            serve_start_children || rc=$?
            if [ "$rc" = 3 ]; then
                serve_drain_children 5
                serve_note "stopped (SIGTERM) during a commanded restart"
                return 0
            fi
            if [ "$rc" != 0 ]; then
                serve_drain_children 5
                serve_note "the commanded restart did not come up — exiting non-zero"
                return 1
            fi
            serve_note "restarted in place"
            continue
        fi

        if ! serve_check_children; then
            serve_note "$SERVE_DEAD_CHILD exited unexpectedly (code $SERVE_DEAD_CODE) — tearing down the other half"
            local dead_code=$SERVE_DEAD_CODE
            serve_drain_children 10
            if [ "$dead_code" -ne 0 ]; then
                return "$dead_code"
            fi
            return 1
        fi

        sleep 1
    done
}

# ── THE LAUNCHER, SERVICE-AWARE ──────────────────────────────────────────────

service_stop_via_systemd() {
    local pid
    pid=$(service_main_pid)
    if [ -z "$pid" ] || [ "$pid" = "0" ] || ! is_process_running "$pid"; then
        log_error "${SERVICE_NAME}.service is active but systemd reports no MainPID (got '${pid:-}')."
        log_info "Stop it over the unit instead: sudo systemctl stop ${SERVICE_NAME}"
        return 1
    fi
    log_info "Stopping ${SERVICE_NAME}.service — SIGTERM to serve (PID $pid); the backend drains, then the unit goes inactive..."
    if ! kill -TERM "$pid" 2>/dev/null; then
        log_error "Could not signal PID $pid."
        return 1
    fi
    local waited=0
    while service_is_active && [ "$waited" -lt 30 ]; do
        sleep 1
        waited=$((waited + 1))
    done
    if service_is_active; then
        log_error "${SERVICE_NAME}.service is still active after ${waited}s."
        return 1
    fi
    log_success "${SERVICE_NAME}.service stopped (inactive)."
    echo "  Start again:  sudo systemctl start ${SERVICE_NAME}"
}

service_restart_via_systemd() {
    local pid
    pid=$(service_main_pid)
    if [ -z "$pid" ] || [ "$pid" = "0" ] || ! is_process_running "$pid"; then
        log_error "${SERVICE_NAME}.service is active but systemd reports no MainPID (got '${pid:-}')."
        log_info "Restart it over the unit instead: sudo systemctl restart ${SERVICE_NAME}"
        return 1
    fi
    log_info "Restarting ${SERVICE_NAME}.service in place — SIGUSR1 to serve (PID $pid); the unit never leaves active..."
    if ! kill -USR1 "$pid" 2>/dev/null; then
        log_error "Could not signal PID $pid."
        return 1
    fi
    sleep 1
    if ! service_is_active; then
        log_error "${SERVICE_NAME}.service left active after SIGUSR1 — see: journalctl -u ${SERVICE_NAME} -n 50"
        return 1
    fi
    log_success "${SERVICE_NAME}.service is restarting in place (stays active)."
}

# ── INSTALL / UNINSTALL THE UNIT ─────────────────────────────────────────────

cmd_install_service() {
    echo ""
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║           🔧 Installing cogitate.service                 ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo ""

    if ! service_available; then
        log_error "systemd is not running on this host — a service unit cannot be installed."
        return 1
    fi

    # The unit runs as the INSTALLING USER (not root, not a service account): the
    # tree, .env, the SQLite databases and the agent workspaces live in that
    # user's home and must stay writable.
    local user_name="${SUDO_USER:-$(id -un)}"
    if [ "$user_name" = "root" ]; then
        log_error "Run this as the user who owns the tree, not as root. sudo is asked for only to write the unit file."
        return 1
    fi
    local user_home
    user_home=$(getent passwd "$user_name" | cut -d: -f6)
    if [ -z "$user_home" ]; then
        log_error "Could not resolve the home directory of '$user_name'."
        return 1
    fi

    # A dev launcher holds this tree → the unit would fight it for the ports.
    if is_process_running "$(get_pid "$BACKEND_PID_FILE")" || is_process_running "$(get_pid "$FRONTEND_PID_FILE")"; then
        log_error "A launcher instance is running — stop it first: ./cogitate.sh stop"
        return 1
    fi

    # serve is production-pinned: the bundle must exist.
    if [ ! -f "$FRONTEND_DIR/dist/index.html" ]; then
        log_info "Building the production bundle (~70s)..."
        mkdir -p "$LOG_DIR"
        if ( cd "$FRONTEND_DIR" && npm run build ) > "$LOG_DIR/service-build.log" 2>&1; then
            log_success "Build complete"
        else
            log_error "Build FAILED — no unit was written."
            tail -5 "$LOG_DIR/service-build.log" | sed 's/^/    /'
            return 1
        fi
    fi

    # The unit carries launcher environment only — HOME, PATH (never inherited:
    # hermes/edge-tts live in ~/.local/bin), and non-default ports. Application
    # config stays in .env.
    local tmp_unit
    tmp_unit=$(mktemp)
    {
        echo "[Unit]"
        echo "Description=Cogitate"
        echo "After=network-online.target"
        echo "Wants=network-online.target"
        echo "StartLimitIntervalSec=300"
        echo "StartLimitBurst=5"
        echo ""
        echo "[Service]"
        echo "Type=simple"
        echo "User=$user_name"
        echo "WorkingDirectory=$SCRIPT_DIR"
        echo "ExecStart=$SCRIPT_DIR/cogitate.sh serve"
        echo "Environment=HOME=$user_home"
        echo "Environment=PATH=$user_home/.local/bin:/usr/local/bin:/usr/bin:/bin"
        if [ "$BACKEND_PORT" != "8000" ]; then
            echo "Environment=COGITATE_BACKEND_PORT=$BACKEND_PORT"
        fi
        if [ "$FRONTEND_PORT" != "5173" ]; then
            echo "Environment=COGITATE_FRONTEND_PORT=$FRONTEND_PORT"
        fi
        echo "Restart=on-failure"
        echo "RestartSec=5"
        echo "TimeoutStopSec=30"
        echo "KillMode=control-group"
        echo ""
        echo "[Install]"
        echo "WantedBy=multi-user.target"
    } > "$tmp_unit"

    log_info "Writing $SERVICE_UNIT_FILE (sudo asks for your password)..."
    if ! sudo tee "$SERVICE_UNIT_FILE" > /dev/null < "$tmp_unit"; then
        rm -f "$tmp_unit"
        log_error "Could not write $SERVICE_UNIT_FILE."
        return 1
    fi
    rm -f "$tmp_unit"

    sudo systemctl daemon-reload || { log_error "systemctl daemon-reload failed."; return 1; }
    if ! sudo systemctl enable --now "${SERVICE_NAME}.service"; then
        log_error "systemctl enable --now ${SERVICE_NAME}.service failed — see: journalctl -u ${SERVICE_NAME} -n 50"
        return 1
    fi

    log_info "Waiting for the service to answer (backend up to 180 s, frontend up to 60 s)..."
    if wait_for_service "$BACKEND_URL/api/v1/health" "Backend" 180 && wait_for_service "$FRONTEND_URL" "Frontend" 60; then
        echo ""
        log_success "${SERVICE_NAME}.service is running at $FRONTEND_URL (production)"
        echo "  Logs:    journalctl -u ${SERVICE_NAME} -f"
        echo "  Status:  ./cogitate.sh status"
        echo "  Remove:  ./cogitate.sh uninstall-service"
        echo ""
        return 0
    fi
    log_error "The unit was enabled but did not answer — see: journalctl -u ${SERVICE_NAME} -n 50 --no-pager"
    return 1
}

cmd_uninstall_service() {
    if ! service_available; then
        log_error "systemd is not running on this host — nothing to uninstall."
        return 1
    fi
    if [ ! -f "$SERVICE_UNIT_FILE" ]; then
        log_info "No ${SERVICE_NAME}.service is installed — nothing to remove."
        return 0
    fi
    log_info "Disabling and stopping ${SERVICE_NAME}.service..."
    if ! sudo systemctl disable --now "${SERVICE_NAME}.service"; then
        log_warning "systemctl disable --now reported a problem (continuing)."
    fi
    if ! sudo rm -f "$SERVICE_UNIT_FILE"; then
        log_error "Could not remove $SERVICE_UNIT_FILE."
        return 1
    fi
    sudo systemctl daemon-reload || log_warning "systemctl daemon-reload reported a problem."
    sudo systemctl reset-failed "${SERVICE_NAME}.service" 2>/dev/null || true
    log_success "${SERVICE_NAME}.service removed."
}

# =============================================================================
# Command Implementations
# =============================================================================

cmd_start() {
    # Under a unit the launcher is not the manager: it never writes .pids beside
    # a unit that would start a second instance at boot.
    if service_is_active; then
        log_error "Cogitate is running as ${SERVICE_NAME}.service — the launcher will not start a second instance."
        echo "  Restart it:  sudo systemctl restart ${SERVICE_NAME}"
        echo "  Stop it:     sudo systemctl stop ${SERVICE_NAME}   (or the dashboard button)"
        return 1
    fi
    if service_unit_installed \
        && ! is_process_running "$(get_pid "$BACKEND_PID_FILE")" \
        && ! is_process_running "$(get_pid "$FRONTEND_PID_FILE")"; then
        log_error "${SERVICE_NAME}.service is installed but inactive — start it as a service:"
        echo "  sudo systemctl start ${SERVICE_NAME}"
        echo "  (A dev launcher beside the unit would put a second copy on the same ports.)"
        return 1
    fi

    echo ""
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║     🚀 Starting Cogitate Development Environment        ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo ""
    
    # Ensure directories exist
    mkdir -p "$PID_DIR" "$LOG_DIR"

    # THE LOG CAP — rotate the unmanaged captures, but only when nothing holds
    # them open (see rotate_logs_if_stopped).
    rotate_logs_if_stopped
    
    local backend_ok=true
    local frontend_ok=true
    
    # Start backend
    start_backend || backend_ok=false
    
    # Start frontend
    start_frontend || frontend_ok=false
    
    echo ""
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║                  📊 Startup Summary                      ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo ""
    
    if $backend_ok; then
        log_success "Backend:  $BACKEND_URL"
    else
        log_error "Backend:  FAILED"
    fi
    
    if $frontend_ok; then
        log_success "Frontend: $FRONTEND_URL"
    else
        log_error "Frontend: FAILED"
    fi
    
    echo ""
    
    if $backend_ok && $frontend_ok; then
        echo "  Access the application: $FRONTEND_URL"
        echo ""
        echo "  To stop: ./cogitate.sh stop"
        echo "  To restart: ./cogitate.sh restart"
        echo "  To view logs: ./cogitate.sh logs"
        echo ""
        return 0
    else
        log_error "One or more services failed to start"
        echo ""
        echo "Check logs with: ./cogitate.sh logs"
        return 1
    fi
}

cmd_stop() {
    # Service-aware: under an active unit there are no .pids to act on — signal
    # serve (systemd's MainPID) and let the backend drain. No sudo.
    if service_is_active; then
        echo ""
        echo "╔══════════════════════════════════════════════════════════╗"
        echo "║     🛑 Stopping Cogitate (cogitate.service)             ║"
        echo "╚══════════════════════════════════════════════════════════╝"
        echo ""
        service_stop_via_systemd
        return $?
    fi

    echo ""
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║     🛑 Stopping Cogitate Development Environment         ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo ""
    
    # Neither stop may abort the other or the closing line: under `set -e` a
    # held-port return 1 skipped the second service AND the "All services
    # stopped" line — and `restart` (cmd_stop then cmd_start) then never started
    # anything, leaving the install DOWN.
    stop_frontend || log_warning "frontend stop reported a problem"
    stop_backend  || log_warning "backend stop reported a problem"

    echo ""
    log_success "All services stopped"
    echo ""
}

cmd_restart() {
    # Service-aware: SIGUSR1 to serve — it drains and relaunches both halves in
    # place, so the unit never leaves active and no start attempt is spent.
    if service_is_active; then
        echo ""
        echo "╔══════════════════════════════════════════════════════════╗"
        echo "║     🔄 Restarting Cogitate (cogitate.service)           ║"
        echo "╚══════════════════════════════════════════════════════════╝"
        echo ""
        service_restart_via_systemd
        return $?
    fi
    cmd_stop
    sleep 2
    cmd_start
}

# ---------------------------------------------------------------------------
# THE MODE SWITCH (2026-09-17).
#
# Switches the frontend between the two builds WITHOUT moving the port — see the
# frontend-mode block at the top for why the origin must not change.
#
# The order is load-bearing, not cosmetic:
#
#   1. THE BUILD, FIRST (production only). It is the one step that can plausibly
#      fail, so it runs while the current server is still serving: a failure
#      then costs nothing. Doing it after the stop would leave the user with no
#      frontend at all.
#   2. THE STOP. The supervisor's whole process GROUP goes down — killing only
#      the recorded pid orphans the npm -> sh -> node/vite chain, which keeps
#      holding the port. stop_process_group verifies the port is actually
#      released and says so if it is not.
#   3. THE START, on the same port, then wait_for_service proves it came up.
#
# A mode change is NOT a build-free operation (production needs the bundle) but
# it is also not a restart of the backend: only the frontend cycles, so an
# in-flight backend task survives.
# ---------------------------------------------------------------------------
cmd_mode() {
    local target="$1"

    case "$target" in
        dev|development)   target="development" ;;
        prod|production)   target="production" ;;
        ""|status)
            if service_is_active; then
                log_info "Frontend mode: production (pinned by ${SERVICE_NAME}.service — no mode switch)"
            else
                log_info "Frontend mode: $FRONTEND_MODE"
                echo "  usage: ./cogitate.sh mode development|production"
            fi
            return 0
            ;;
        *)
            log_error "Unknown mode: $target"
            echo "  usage: ./cogitate.sh mode development|production"
            return 1
            ;;
    esac

    # Under a unit the frontend is pinned to the built bundle: there is no mode
    # switch under a service (and no supervisor whose restart loop the switch
    # would have to defeat).
    if service_is_active; then
        log_error "Cogitate is running as ${SERVICE_NAME}.service — the frontend is pinned to production."
        echo "  Rebuild the bundle with 'npm run build' in frontend/, then: sudo systemctl restart ${SERVICE_NAME}"
        return 1
    fi

    echo ""
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║     🔀  Switching the frontend mode                      ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo ""

    if [ "$target" = "$FRONTEND_MODE" ] && is_process_running "$(get_pid "$FRONTEND_PID_FILE")"; then
        log_info "Frontend is already serving $target — nothing to do"
        return 0
    fi

    # ── 1. THE BUILD GATE (production only, and it comes first) ────────────
    if [ "$target" = "production" ]; then
        log_info "Building the production bundle (~70s — this is the slow part)..."
        mkdir -p "$LOG_DIR"
        if (cd "$FRONTEND_DIR" && npm run build) > "$LOG_DIR/mode-build.log" 2>&1; then
            log_success "Build complete"
        else
            log_error "Build FAILED — the frontend is untouched, still in $FRONTEND_MODE mode"
            echo "  last lines of $LOG_DIR/mode-build.log:"
            tail -5 "$LOG_DIR/mode-build.log" | sed 's/^/    /'
            return 1
        fi
    fi

    # ── 2. THE STOP (the same port must be released before the rebind) ─────
    export COGITATE_FRONTEND_MODE="$target"
    if ! stop_frontend; then
        log_error "The frontend did not stop cleanly — not switching (the port is still held)"
        export COGITATE_FRONTEND_MODE="$FRONTEND_MODE"
        return 1
    fi

    mkdir -p "$PID_DIR"
    printf '%s\n' "$target" > "$FRONTEND_MODE_FILE"
    FRONTEND_MODE="$target"

    # ── 3. THE START, on the same port, verified ──────────────────────────
    if start_frontend; then
        echo ""
        log_success "Frontend is now serving $target mode"
        echo "  Reload your browser tabs — they are still running the previous build."
        echo ""
        return 0
    fi

    log_error "Frontend failed to start in $target mode"
    log_info "The mode file records '$target'. To go back: ./cogitate.sh mode development"
    return 1
}

cmd_status() {
    echo ""
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║            📋 Cogitate Service Status                    ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo ""
    
    # The unit, when it manages the app: there are no .pids to read, and status
    # says WHICH manager owns the app rather than guessing from PID files.
    if service_is_active; then
        local serve_pid
        serve_pid=$(service_main_pid)
        log_success "Service:  ${SERVICE_NAME}.service active (systemd, MainPID: ${serve_pid:-?}, production)"
        curl -s "$BACKEND_URL/api/v1/health" 2>/dev/null && echo "" || log_warning "Backend health check failed"
        curl -sf -m 2 "$FRONTEND_URL" >/dev/null 2>&1 \
            && log_success "Frontend: Responding on $FRONTEND_URL" \
            || log_warning "Frontend: Not responding on $FRONTEND_URL"
        echo ""
        echo "Related processes:"
        ps aux | grep -E "uvicorn|vite|npm.*dev" | grep -v grep | awk '{printf "  PID %s: %s\n", $2, $11}'
        echo ""
        return 0
    fi
    if service_unit_installed; then
        log_info "Service:  ${SERVICE_NAME}.service is installed but inactive (start: sudo systemctl start ${SERVICE_NAME})"
        echo ""
    fi

    # Backend status
    local backend_pid=$(get_pid "$BACKEND_PID_FILE")
    if is_process_running "$backend_pid"; then
        log_success "Backend:  Running (PID: $backend_pid)"
        curl -s "$BACKEND_URL/api/v1/health" 2>/dev/null && echo "" || log_warning "Health check failed"
    else
        log_error "Backend:  Stopped"
        [ -n "$backend_pid" ] && log_warning "Stale PID file (process not running)"
    fi
    
    echo ""
    
    # Frontend status — and WHICH BUILD it serves. The two builds are otherwise
    # behaviourally identical, so the mode is the only thing that explains why
    # the UI feels different, and status is where the user looks to find out.
    local frontend_pid=$(get_pid "$FRONTEND_PID_FILE")
    if is_process_running "$frontend_pid"; then
        log_success "Frontend: Running (PID: $frontend_pid, mode: $FRONTEND_MODE)"
        curl -s "$FRONTEND_URL" > /dev/null 2>&1 && log_success "Responding on $FRONTEND_URL" || log_warning "Not responding"
    else
        log_error "Frontend: Stopped"
        log_info "Mode recorded: $FRONTEND_MODE"
        [ -n "$frontend_pid" ] && log_warning "Stale PID file (process not running)"
    fi
    
    echo ""
    
    # Show all related processes
    echo "Related processes:"
    ps aux | grep -E "uvicorn|vite|npm.*dev" | grep -v grep | awk '{printf "  PID %s: %s\n", $2, $11}'
    
    echo ""
}

# ── RELEASE ──────────────────────────────────────────────────────────────────
# cmd_release — THE ARTIFACT A PERSON DOWNLOADS INSTEAD OF CLONING (2026-11-22).
#
# `git archive` is the right tool here, not a shortcut: it emits only TRACKED files, so `.env`,
# `data/`, `local/`, `todo/`, `node_modules/`, `.venv/` and every test artifact are excluded BY
# CONSTRUCTION rather than by an ignore-list that drifts out of date. The prefix makes the tarball
# unpack into its own directory, and `./cogitate.sh install` then skips git entirely (no `.git` in
# the tree), which is the whole point of shipping this way.
#
# The commit must be clean: a release that cannot be rebuilt from a commit is not a release.
# ────────────────────────────────────────────────────────────────────────────
cmd_release() {
    cd "$SCRIPT_DIR" || return 1

    command -v git >/dev/null 2>&1 || {
        log_error "release builds from tracked files, so it needs git on THIS machine (users do not)."
        return 1
    }
    git rev-parse --git-dir >/dev/null 2>&1 || {
        log_error "not a git repository — there is nothing to release from here."
        return 1
    }

    local dirty
    dirty="$(git status --porcelain | wc -l | tr -d ' ')"
    if [ "$dirty" != "0" ]; then
        git status --short | head -5
        log_error "${dirty} uncommitted file(s) — commit or stash first, so the artifact matches a commit."
        return 1
    fi

    local version slug sha bytes entries
    version="$(sed -n 's/^version *= *"\([^"]*\)".*/\1/p' pyproject.toml | head -1)"
    if [ -z "$version" ]; then
        log_error "could not read the version from pyproject.toml"
        return 1
    fi
    slug="cogitate-${version}"
    sha="$(git rev-parse --short HEAD)"

    # THE INSTALL LINE NAMES THE RELEASE (2026-12-11): the README pins the tarball's filename at the top
    # and again in Quick Start. A release whose README names a different file is a download that 404s for
    # the first new user who tries it, so refuse rather than ship that.
    if [ -f README.md ] && ! grep -q -- "${slug}.tar.gz" README.md; then
        log_error "README.md does not name ${slug}.tar.gz — update the install line (top) and Quick Start."
        return 1
    fi

    mkdir -p dist
    rm -f "dist/${slug}.tar.gz" "dist/${slug}.tar.gz.sha256"

    log_info "Archiving tracked files at ${sha}…"
    if ! git archive --format=tar.gz --prefix="${slug}/" -o "dist/${slug}.tar.gz" HEAD; then
        log_error "git archive failed"
        return 1
    fi
    ( cd dist && sha256sum "${slug}.tar.gz" > "${slug}.tar.gz.sha256" )

    bytes="$(du -h "dist/${slug}.tar.gz" | cut -f1)"
    entries="$(tar tzf "dist/${slug}.tar.gz" | wc -l | tr -d ' ')"
    log_success "dist/${slug}.tar.gz — ${bytes}, ${entries} entries, commit ${sha}"
    log_info "sha256: $(cut -d' ' -f1 "dist/${slug}.tar.gz.sha256")"
    echo ""
    echo "  What a user does with it — no clone, no key, no git:"
    echo "    tar xzf ${slug}.tar.gz && cd ${slug}"
    echo "    ./cogitate.sh install"
    echo "    ./cogitate.sh start"
    echo ""
    echo "  Verify the download first:"
    echo "    sha256sum -c ${slug}.tar.gz.sha256"
    echo ""
    return 0
}

# ── VERIFY ───────────────────────────────────────────────────────────────────
# The acceptance check: ONE readiness read of the RUNNING backend, quoted by the
# install page and the agent skill. It prints `remaining` — the single number a
# new user is told — and exits non-zero when something is still unmet.
cmd_verify() {
    local py="$SCRIPT_DIR/.venv/bin/python"

    if [ ! -x "$py" ]; then
        log_error "No .venv here — run ./cogitate.sh install first."
        return 2
    fi
    "$py" "$SCRIPT_DIR/scripts/core/verify_readiness.py" --url "$BACKEND_URL" "$@"
}

cmd_logs() {
    echo ""
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║              📜 Recent Service Logs                      ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo ""
    
    echo "=== Backend Startup Log ==="
    if [ -f "$BACKEND_LOG" ]; then
        tail -30 "$BACKEND_LOG"
    else
        echo "No backend log found"
    fi
    
    echo ""
    echo "=== Frontend Startup Log ==="
    if [ -f "$FRONTEND_LOG" ]; then
        tail -30 "$FRONTEND_LOG"
    else
        echo "No frontend log found"
    fi
    
    echo ""
    echo "=== Application Logs ==="
    if [ -d "$LOG_DIR" ]; then
        ls -la "$LOG_DIR"/*.log 2>/dev/null | awk '{print "  " $9}'
        echo ""
        echo "View full logs:"
        echo "  Backend:  tail -f $BACKEND_LOG"
        echo "  Frontend: tail -f $FRONTEND_LOG"
        echo "  App:      tail -f $LOG_DIR/app.log"
    fi
    
    echo ""
}

# =============================================================================
# INSTALL — the one bootstrap (2026-11-18, Phase D)
# =============================================================================
# THE CONTRACT: a fresh clone plus this one command is a working install. Every
# other delivery path (a .deb, an agent-driven install) is a wrapper over THIS
# function, so what it does is what "installed" is allowed to mean.
#
# WHAT IT TOUCHES, and why each piece is here:
#   git    — apt. Needed to clone, and what a contributor keeps anyway.
#   uv     — astral's installer into ~/.local/bin. It brings its OWN Python 3.14
#            (the distro ships 3.12; the project pins 3.14 in .python-version),
#            so Python is never the user's problem and an apt upgrade cannot
#            break the interpreter under the venv.
#   node   — NodeSource 22.x. The frontend's toolchain needs ≥22.12 (mermaid 12
#            declares it; Vite 7 needs ≥20) and the distro's nodejs is 18, while
#            node is a RUNTIME dependency in BOTH frontend modes — the launcher
#            runs `npx vite` / `npx vite preview`.
#   .env   — copied from .env.example when absent. NEVER overwritten.
#   deps   — `uv sync` (backend + root workspace) and `npm ci` (frontend).
#
# WHAT IT DELIBERATELY DOES NOT DO: start anything (that is `start`), and
# provision Exa — Exa ships present-but-inactive, activation is the user's
# decision, and the ACP runtime arrives with that decision, not before it.
#
# Every step is idempotent (re-running reports "present" and moves on) and every
# step VERIFIES its own result instead of trusting an exit code.
# =============================================================================

NODE_MAJOR_MIN=22
UV_INSTALL_URL="https://astral.sh/uv/install.sh"
NODE_SETUP_URL="https://deb.nodesource.com/setup_${NODE_MAJOR_MIN}.x"

install_have() {
    command -v "$1" >/dev/null 2>&1
}

# sudo only when we are not already root — so the installer also works as root
# in a container or a test VM without inventing a `sudo` that does not exist.
install_as_root() {
    if [ "$(id -u)" -eq 0 ]; then
        "$@"
    else
        sudo "$@"
    fi
}

install_node_ok() {
    install_have node || return 1
    local major
    major="$(node --version 2>/dev/null | sed 's/^v//' | cut -d. -f1)"
    case "$major" in ''|*[!0-9]*) return 1 ;; esac
    [ "$major" -ge "$NODE_MAJOR_MIN" ]
}

# One step at a time, each named — so a failure says WHERE it stopped instead of
# leaving the user to read a wall of apt output.
install_step() {
    local label="$1"
    shift
    if ! "$@"; then
        log_error "Install stopped at: $label"
        return 1
    fi
}

install_preflight() {
    if ! install_have apt-get; then
        log_error "No apt-get found. This installer supports Debian, Ubuntu and Mint."
        return 1
    fi
    if ! install_have curl; then
        log_error "curl is missing. Install it first: sudo apt-get install -y curl"
        return 1
    fi
    return 0
}

install_git() {
    # GIT IS A CLONE DEPENDENCY, NOT AN INSTALL DEPENDENCY (2026-11-22). A release tarball carries the
    # source without a repository, so a box that only runs the app needs no git at all — and demanding
    # it turned a two-minute install into an apt round-trip for nothing.
    if [ ! -d "$SCRIPT_DIR/.git" ]; then
        log_success "git not needed (release copy — no repository to update from)"
        return 0
    fi
    if install_have git; then
        log_success "git present ($(git --version | awk '{print $3}'))"
        return 0
    fi
    log_info "Installing git (apt)…"
    install_as_root apt-get update -qq
    install_as_root env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq git
    if ! install_have git; then
        log_error "git is still missing after the apt install."
        return 1
    fi
    log_success "git installed ($(git --version | awk '{print $3}'))"
}

install_uv() {
    if install_have uv; then
        log_success "uv present ($(uv --version))"
        return 0
    fi
    log_info "Installing uv (astral installer, into ~/.local/bin)…"
    curl -LsSf "$UV_INSTALL_URL" | sh
    export PATH="$HOME/.local/bin:$PATH"
    if ! install_have uv; then
        log_error "uv is not on PATH after the install — expected $HOME/.local/bin/uv"
        return 1
    fi
    log_success "uv installed ($(uv --version)) to $HOME/.local/bin"
}

install_node() {
    if install_node_ok; then
        log_success "Node present ($(node --version))"
        return 0
    fi
    if install_have node; then
        log_warning "Node $(node --version) is older than ${NODE_MAJOR_MIN} — replacing it with NodeSource ${NODE_MAJOR_MIN}.x"
    fi
    log_info "Installing Node.js ${NODE_MAJOR_MIN}.x (NodeSource apt repo)…"
    curl -fsSL "$NODE_SETUP_URL" | install_as_root bash -
    install_as_root env DEBIAN_FRONTEND=noninteractive apt-get install -y -qq nodejs
    if ! install_node_ok; then
        log_error "Node.js >= ${NODE_MAJOR_MIN} is still missing (found: $(node --version 2>/dev/null || echo none))."
        # SAY THE CAUSE, because the line above is a symptom and the two `sudo:` lines most people
        # meet here are the cause (measured 2026-11-21 on a user with no sudo: EXIT 1, "stopped at:
        # node", and nothing saying that root was the missing thing).
        if [ "$(id -u)" -ne 0 ]; then
            log_error "Node installs system-wide, so this step needs root. Run this install from a"
            log_error "terminal where sudo can prompt for your password — or install Node.js ${NODE_MAJOR_MIN}+"
            log_error "yourself and re-run; every other step works as your own user."
        fi
        return 1
    fi
    log_success "Node installed ($(node --version), npm $(npm --version))"
}

install_env_file() {
    if [ -f "$SCRIPT_DIR/.env" ]; then
        log_success ".env present (left untouched)"
        return 0
    fi
    if [ ! -f "$SCRIPT_DIR/.env.example" ]; then
        log_error ".env.example is missing — cannot create .env."
        return 1
    fi
    cp "$SCRIPT_DIR/.env.example" "$SCRIPT_DIR/.env"
    log_success ".env created from .env.example (no keys set — the app starts without them)"
}

install_python_deps() {
    log_info "Syncing Python dependencies (uv sync; Python 3.14 is uv-managed)…"
    if ! ( cd "$SCRIPT_DIR" && uv sync ); then
        log_error "uv sync failed — see its output above."
        return 1
    fi
    local py="$SCRIPT_DIR/.venv/bin/python"
    if [ ! -x "$py" ]; then
        log_error "uv sync finished but $py does not exist."
        return 1
    fi
    log_success "Python dependencies installed ($("$py" --version 2>&1) in .venv)"
}

install_frontend_deps() {
    local lock="$FRONTEND_DIR/package-lock.json"
    local stamp="$FRONTEND_DIR/node_modules/.cogitate-lock.sha256"
    local want

    if [ ! -f "$lock" ]; then
        log_error "frontend/package-lock.json is missing — npm ci needs it."
        return 1
    fi

    # npm ci is a WIPE + reinstall, so an unconditional re-run costs minutes and
    # re-downloads everything. The stamp is the lockfile's hash, kept INSIDE
    # node_modules: derived state that cannot outlive the tree it describes, and
    # any edit to package-lock.json invalidates it by construction.
    want="$(sha256sum "$lock" | awk '{print $1}')"
    if [ -d "$FRONTEND_DIR/node_modules/vite" ] && [ -f "$stamp" ] \
        && [ "$(cat "$stamp" 2>/dev/null)" = "$want" ]; then
        log_success "Frontend dependencies present (package-lock.json unchanged)"
        return 0
    fi

    log_info "Installing frontend dependencies (npm ci)…"
    if ! ( cd "$FRONTEND_DIR" && npm ci --no-audit --no-fund ); then
        log_error "npm ci failed — see its output above."
        return 1
    fi
    if [ ! -d "$FRONTEND_DIR/node_modules/vite" ]; then
        log_error "npm ci finished but frontend/node_modules/vite is missing."
        return 1
    fi
    printf '%s' "$want" > "$stamp"
    local vite_ver
    vite_ver="$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' "$FRONTEND_DIR/node_modules/vite/package.json" | head -1)"
    log_success "Frontend dependencies installed (vite ${vite_ver:-unknown})"
}

# THE POINT OF THE WHOLE SCRIPT: prove the install, do not assume it. Three
# checks that between them catch every way this can half-succeed — the wrong
# interpreter, a missing runtime dependency, a dead frontend toolchain.
install_verify() {
    local py="$SCRIPT_DIR/.venv/bin/python" out pinned

    pinned="$(tr -d '[:space:]' < "$SCRIPT_DIR/.python-version" 2>/dev/null)"
    if ! out="$("$py" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>&1)"; then
        log_error "Cannot run $py"
        printf '%s\n' "$out" | sed 's/^/    /'
        return 1
    fi
    if [ -n "$pinned" ] && [ "$out" != "$pinned" ]; then
        log_error "The venv runs Python $out but the project pins $pinned (.python-version)."
        return 1
    fi
    log_success "Interpreter check: Python $out in .venv"

    if ! out="$( cd "$BACKEND_DIR" && "$py" -c 'from app.main import app' 2>&1 )"; then
        log_error "The backend does not import — a runtime dependency is missing or broken:"
        printf '%s\n' "$out" | tail -15 | sed 's/^/    /'
        return 1
    fi
    log_success "Import check: app.main loads with every runtime dependency"

    if ! install_have node || ! install_have npm; then
        log_error "node/npm are not on PATH."
        return 1
    fi
    log_success "Toolchain check: node $(node --version), npm $(npm --version)"
}

cmd_install() {
    echo ""
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║                📦 Installing Cogitate                    ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo ""
    echo "  Node.js ${NODE_MAJOR_MIN} installs system-wide via apt (it may ask for your password)."
    echo "  uv and Python 3.14 go to ~/.local. The project's own dependencies go into"
    echo "  .venv and frontend/node_modules. Nothing is started."
    echo ""

    # uv lives in ~/.local/bin. A fresh interactive shell has it on PATH via
    # ~/.profile, but a non-login shell does not — and without this a re-run
    # would not SEE the uv it installed last time and would reinstall it.
    case ":$PATH:" in
        *":$HOME/.local/bin:"*) ;;
        *) PATH="$HOME/.local/bin:$PATH"; export PATH ;;
    esac

    install_step "preflight"      install_preflight       || return 1
    install_step "git"            install_git             || return 1
    install_step "uv"             install_uv              || return 1
    install_step "node"           install_node            || return 1
    install_step ".env"           install_env_file        || return 1
    install_step "python deps"    install_python_deps     || return 1
    install_step "frontend deps"  install_frontend_deps   || return 1
    install_step "verification"   install_verify          || return 1

    echo ""
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║                 ✅ Install complete                      ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo ""
    echo "  Start it:   ./cogitate.sh start"
    echo "  Then open:  $FRONTEND_URL"
    echo ""
    echo "  Nothing answers yet, and that is the one step left:"
    echo "    1.  ./cogitate.sh start"
    echo "    2.  open http://localhost:5173/setup?tab=express and pick a model"
    echo ""
    echo "  Express setup: choose one model, paste its key, press once. That sets"
    echo "  chat, titles, summaries, workflows and memory, and seeds the shipped"
    echo "  agent (Chester). The reporters are installed from their packages. No"
    echo "  key at all? The app still starts and navigates — every screen says"
    echo "  what is missing."
    echo ""
    echo "  Exa is included and INACTIVE. When you want it, see what it needs:"
    echo "    uv run python scripts/core/activate_exa.py"
    echo ""
    echo "  Prefer a terminal? The same shortlist is here:"
    echo "    uv run python scripts/core/setup_models.py --list-picks"
    echo ""
    echo "  To undo this install: ./cogitate.sh uninstall   (add --purge to remove the data too)"
    echo ""
    return 0
}

# ── UNINSTALL ────────────────────────────────────────────────────────────────
# THE WAY BACK (2026-12-11). `install` leaves about 1.2 GB of git-ignored state in the tree — the
# .venv, frontend/node_modules and the production build, plus the installation's own data (the
# SQLite database, each agent's workspace, data/, .env) — and nothing removed it: the only
# documented route was `git clean -xdff`, an uninstall nobody is told about.
#
# TWO TIERS, and the default is the conservative one:
#   toolchain — rebuildable by `install`; removed by default.
#   data      — the user's chats, memory, agent workspaces, uninstalled agents' career archives
#               and keys; removed only with `--purge`, which says so again before it acts. There
#               is no undo for that half.
#
# NOT removed, on purpose: the OS toolchain `install` adds (git, Node.js, uv, and the Python uv
# manages in ~/.local) — another project on this machine may use it, and apt-removing Node is not
# this script's call — and the source tree itself, which is the user's to delete.
# ────────────────────────────────────────────────────────────────────────────
UNINSTALL_TOOLCHAIN=(
    ".venv"
    "frontend/node_modules"
    "frontend/dist"
    "logs"
    "backend/logs"
    ".pids"
)
# `agents/*/` rather than `agents`: the directory carries a tracked `.gitkeep`, and a purge has no
# reason to leave the source tree dirty.
UNINSTALL_DATA=(
    ".env"
    "cogitate.db"
    "cogitate.db-wal"
    "cogitate.db-shm"
    "data"
    ".hermes"
    ".exa-workspace"
    # the career records of uninstalled agents — the notes, beats and reports an uninstall
    # archives instead of trashing. Data tier: a plain uninstall keeps them, --purge removes them.
    "agent-archive"
)

uninstall_human() {
    # KB -> "533M". Not numfmt: one fewer thing that has to exist on the box.
    awk -v k="$1" 'BEGIN {
        split("K M G", u, " "); i = 1
        while (k >= 1024 && i < 3) { k /= 1024; i++ }
        printf "%.0f%s", k, u[i]
    }'
}

uninstall_kb() {
    # One path's size in KB, always numeric — a `du` that fails must not become an empty addend.
    local k
    k="$(du -sk -- "$1" 2>/dev/null | cut -f1)"
    echo "${k:-0}"
}

cmd_uninstall() {
    local purge=0 yes=0 dry=0 arg
    for arg in "$@"; do
        case "$arg" in
            --purge)   purge=1 ;;
            --yes|-y)  yes=1 ;;
            --dry-run) dry=1 ;;
            -h|--help)
                echo "usage: ./cogitate.sh uninstall [--purge] [--yes] [--dry-run]"
                echo "  removes what ./cogitate.sh install created (toolchain by default)"
                echo "  --purge    also remove the installation's data: database, data/, agents' workspaces, agent-archive/, .env"
                echo "  --yes      skip the confirmation (for scripts; nothing happens without it in a pipe)"
                echo "  --dry-run  list what would be removed, touch nothing"
                return 0
                ;;
            *)
                log_error "unknown option: $arg"
                echo "usage: ./cogitate.sh uninstall [--purge] [--yes] [--dry-run]"
                return 2
                ;;
        esac
    done

    # A wrong cwd must not prune an unrelated tree: this script IS the app's own launcher, so the
    # two files it runs are the proof it is standing in one.
    if [ ! -f "$SCRIPT_DIR/pyproject.toml" ] || [ ! -f "$BACKEND_DIR/app/main.py" ]; then
        log_error "$SCRIPT_DIR is not a Cogitate tree — nothing removed."
        return 1
    fi

    echo ""
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║                🧹 Uninstalling Cogitate                  ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo ""

    local -a candidates=()
    local kb=0 size path

    echo "  Toolchain (rebuilt by ./cogitate.sh install):"
    for path in "${UNINSTALL_TOOLCHAIN[@]}"; do
        if [ -e "$SCRIPT_DIR/$path" ]; then
            size="$(du -sh -- "$SCRIPT_DIR/$path" 2>/dev/null | cut -f1)"
            kb=$((kb + $(uninstall_kb "$SCRIPT_DIR/$path")))
            printf '    %-26s %s\n' "$path" "${size:-?}"
            candidates+=("$path")
        fi
    done

    local unit_present=0
    if service_available && [ -f "$SERVICE_UNIT_FILE" ]; then
        unit_present=1
        echo ""
        echo "  Systemd unit (disabled and removed with the rest):"
        echo "    ${SERVICE_NAME}.service"
    fi

    if [ "$purge" = 1 ]; then
        echo ""
        echo "  The installation's own data — INCLUDED, no undo:"
        for path in "${UNINSTALL_DATA[@]}"; do
            if [ -e "$SCRIPT_DIR/$path" ]; then
                size="$(du -sh -- "$SCRIPT_DIR/$path" 2>/dev/null | cut -f1)"
                kb=$((kb + $(uninstall_kb "$SCRIPT_DIR/$path")))
                printf '    %-26s %s\n' "$path" "${size:-?}"
                candidates+=("$path")
            fi
        done
        local agent_dir
        for agent_dir in "$SCRIPT_DIR"/agents/*/; do
            [ -d "$agent_dir" ] || continue
            path="agents/$(basename "$agent_dir")"
            size="$(du -sh -- "$agent_dir" 2>/dev/null | cut -f1)"
            kb=$((kb + $(uninstall_kb "$agent_dir")))
            printf '    %-26s %s\n' "$path" "${size:-?}"
            candidates+=("$path")
        done
    else
        echo ""
        echo "  Kept (add --purge to remove these too):"
        echo "    .env, cogitate.db, data/, agents' workspaces, agent-archive/, .hermes/, .exa-workspace/"
    fi

    echo ""
    echo "  Untouched: git, Node.js, uv and Python (shared toolchain), and the source tree."
    echo ""

    if [ "${#candidates[@]}" -eq 0 ] && [ "$unit_present" = 0 ]; then
        log_info "nothing to remove — this looks already uninstalled."
        return 0
    fi

    echo "  Total: about $(uninstall_human "$kb")"
    echo ""

    if [ "$dry" = 1 ]; then
        log_info "--dry-run: nothing was removed."
        return 0
    fi

    if [ "$yes" != 1 ]; then
        # NOTHING is removed without a confirmation. A pipe has no one to ask, so it refuses and
        # names the flag rather than assuming a yes.
        if [ ! -t 0 ]; then
            log_error "no confirmation available (stdin is not a terminal)."
            log_info "Re-run with --yes to confirm, or run it in a terminal."
            return 1
        fi
        local question="Remove the above?"
        if [ "$purge" = 1 ]; then
            question="Remove the above, INCLUDING the data? This cannot be undone."
        fi
        printf '  %s (y/N) ' "$question"
        local answer
        read -r answer
        case "$answer" in
            y|Y|yes|YES) ;;
            *) log_info "aborted — nothing removed."; return 1 ;;
        esac
    fi

    # Stop first: a running backend holds cogitate.db open (WAL), and vite holds node_modules.
    # Guarded for the same reason as cmd_stop — a held-port return 1 must not abort a
    # removal the user already confirmed, before a single path is touched.
    # A systemd unit is part of what install created: disable and remove it (which also
    # stops the service serve owns — the PID-file stop below has nothing to kill then).
    local unit_removed=0
    if [ "$unit_present" = 1 ]; then
        if cmd_uninstall_service; then
            unit_removed=1
        else
            log_warning "the service unit reported a problem (continuing)"
        fi
    fi
    stop_frontend || log_warning "frontend stop reported a problem (continuing)"
    stop_backend  || log_warning "backend stop reported a problem (continuing)"

    local failed=0 removed=$unit_removed
    for path in "${candidates[@]}"; do
        rm -rf -- "$SCRIPT_DIR/$path"
        if [ -e "$SCRIPT_DIR/$path" ]; then
            log_error "$path is still there — remove it by hand and check what holds it."
            failed=1
        else
            log_success "removed $path"
            removed=$((removed + 1))
        fi
    done

    echo ""
    if [ "$failed" -ne 0 ]; then
        log_error "uninstall incomplete — $removed removed, some paths remain (see above)."
        return 1
    fi
    log_success "Uninstalled — $removed path(s) removed, about $(uninstall_human "$kb") freed."
    if [ "$purge" != 1 ]; then
        echo "  Your data is still here (.env, cogitate.db, data/, agents/, agent-archive/). './cogitate.sh uninstall --purge' removes it."
    fi
    echo "  Install again: ./cogitate.sh install"
    echo ""
    return 0
}

cmd_help() {
    echo ""
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║           🔧 Cogitate Development Manager                ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo ""
    echo "Usage: ./cogitate.sh <command>"
    echo ""
    echo "Commands:"
    echo "  install   - Install the toolchain and dependencies (run this first)"
    echo "  start     - Start all services (backend + frontend)"
    echo "  serve     - Run both halves in the foreground (systemd / container entrypoint)"
    echo "  stop      - Stop all services gracefully"
    echo "  restart   - Stop then start all services (in place under a unit)"
    echo "  install-service   - Install cogitate.service and enable it at boot (asks for sudo)"
    echo "  uninstall-service - Disable and remove cogitate.service"
    echo "  mode      - Switch the frontend: development | production"
    echo "  status    - Show service status and health"
    echo "  verify    - Check the install can actually answer (one readiness verdict)"
    echo "  release   - Build dist/cogitate-<version>.tar.gz — the artifact a user downloads"
    echo "  uninstall - Remove what install created (data kept unless --purge)"
    echo "  logs      - Show recent logs from all services"
    echo "  help      - Show this help message"
    echo ""
    echo "Examples:"
    echo "  ./cogitate.sh start          # Start everything"
    echo "  ./cogitate.sh status         # Check what's running"
    echo "  ./cogitate.sh logs           # View recent logs"
    echo "  ./cogitate.sh restart        # Restart after code changes"
    echo "  ./cogitate.sh mode prod      # Serve the built bundle (faster UI)"
    echo "  ./cogitate.sh mode dev       # Back to the dev server"
    echo "  ./cogitate.sh install-service  # Run at boot as cogitate.service"
    echo ""
    echo "URLs:"
    echo "  Frontend: $FRONTEND_URL"
    echo "  Backend:  $BACKEND_URL"
    echo "  API Docs: $BACKEND_URL/docs"
    echo ""
}

# =============================================================================
# Signal Handlers (for crash reporting)
# =============================================================================

setup_signal_handlers() {
    trap 'log_warning "SIGINT received"; cmd_stop; exit 130' INT
    trap 'log_warning "SIGTERM received"; cmd_stop; exit 143' TERM
}

# =============================================================================
# Main Entry Point
# =============================================================================

main() {
    setup_signal_handlers
    
    local command="${1:-help}"
    
    case "$command" in
        install)
            cmd_install
            ;;
        start)
            cmd_start
            ;;
        serve)
            cmd_serve
            ;;
        install-service)
            cmd_install_service
            ;;
        uninstall-service)
            cmd_uninstall_service
            ;;
        stop)
            cmd_stop
            ;;
        restart)
            cmd_restart
            ;;
        mode)
            cmd_mode "${2:-status}"
            ;;
        status)
            cmd_status
            ;;
        verify)
            cmd_verify "${@:2}"
            ;;
        release)
            cmd_release
            ;;
        uninstall)
            cmd_uninstall "${@:2}"
            ;;
        logs)
            cmd_logs
            ;;
        help|--help|-h)
            cmd_help
            ;;
        *)
            log_error "Unknown command: $command"
            echo ""
            cmd_help
            exit 1
            ;;
    esac
}

# Run main with all arguments
main "$@"
