# syntax=docker/dockerfile:1
#
# Cogitate — the core container image.
#
# Two stages on one pinned base: the frontend stage builds the bundle with Node
# 22 + the lockfile; the runtime stage carries the tracked tree, uv's Python
# 3.14 and .venv from uv.lock, the built bundle and the full node_modules
# (vite preview needs vite + its config plugins, which are devDependencies),
# then runs `./cogitate.sh serve` — the same foreground seam the systemd unit
# runs — on one port, 5173. State lives in one named volume at /state, seeded
# and wired by docker/entrypoint.sh.
#
# What is NOT here, on purpose (wiki/issues/resolved/container-image/container-image-the-map.md):
# Hermes (Exa's ACP runtime), the edge-tts CLI, the whisper bridge. Each is
# reached through the seam the app already has; see README "Run it in a
# container".
#
# Pins: the two base images by digest; Python from .python-version via uv;
# Python deps from uv.lock (uv sync --frozen); Node deps from
# frontend/package-lock.json (npm ci).

# ── stage 1: the frontend bundle ─────────────────────────────────────────────
FROM node:22-slim@sha256:bb1bfa8eeb0ecbb463fc52f1b689d147b73f53cc57ab6cf0d22eb27504e27070 AS frontend

WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

# vite.config.ts reads ../pyproject.toml for VITE_APP_VERSION — copy it before
# the build or the bundle bakes 0.0.0-dev.
COPY pyproject.toml /app/pyproject.toml
COPY frontend/ ./
RUN npm run build

# ── stage 2: the runtime ─────────────────────────────────────────────────────
FROM node:22-slim@sha256:bb1bfa8eeb0ecbb463fc52f1b689d147b73f53cc57ab6cf0d22eb27504e27070 AS runtime

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    HOME=/root \
    UV_PYTHON_INSTALL_DIR=/opt/uv/python \
    UV_PYTHON_PREFERENCE=only-managed \
    UV_LINK_MODE=copy

# curl: `serve`'s health wait (cogitate.sh). ca-certificates: outbound HTTPS to
# the user's LLM endpoints. bash and sed are in the Debian slim base.
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl ca-certificates \
 && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.9.7@sha256:ba4857bf2a068e9bc0e64eed8563b065908a4cd6bfb66b531a9c424c8e25e142 /uv /uvx /usr/local/bin/

WORKDIR /app

# The tracked tree (the build context is .dockerignore-filtered: no host
# state, no host toolchains).
COPY . .

# The frontend stage's tree — source + node_modules + built dist — replaces
# the source-only copy above so `npx vite preview` can load vite.config.ts.
COPY --from=frontend /app/frontend ./frontend

# Python 3.14 per .python-version, then the lockfile's exact set.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv python install \
 && uv sync --frozen --no-dev

COPY docker/entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

VOLUME ["/state"]
EXPOSE 5173

# Probe the backend directly (the frontend's /api proxy reaches it too, but the
# backend answering is the condition `serve` itself waits on).
HEALTHCHECK --interval=30s --timeout=5s --start-period=180s --retries=3 \
    CMD curl -fsS http://localhost:8000/api/v1/health >/dev/null || exit 1

ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]
CMD ["./cogitate.sh", "serve"]
