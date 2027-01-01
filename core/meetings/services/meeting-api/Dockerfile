# syntax=docker/dockerfile:1
# Meeting-api (v0.12 P4) — the unified modular-monolith control plane (lifecycle · bot_spawn ·
# collector · recordings). The entrypoint ALSO starts the background loops (segment consumer ·
# webhook retry-drain · scheduler tick / join-retry) alongside the HTTP app via the lifespan.
#
# Build context: the v0.12 carve root (compose `context: ../..`). Wider than the other three
# services because meeting_api validates AT THE SEAM (P8): it loads the sealed invocation.v1 /
# lifecycle.v1 / webhook.v1 / runtime.v1 / schedule.v1 schemas BY PATH at import (walking up from
# the module to find `meetings/contracts/...` and `runtime/contracts/...`), so those frozen
# contract files must be vendored into the image alongside src/.
FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76

# Finalized WebM duration/cues; stream-copy only, no re-encoding.
RUN apt-get update && apt-get upgrade -y --no-install-recommends && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*

# uv release tarball (ghcr.io is unreachable in this build env) — pinned and SHA-256 verified.
ARG UV_VERSION=0.13.4
RUN set -eu; \
    case "$(dpkg --print-architecture)" in \
      amd64) triple=x86_64-unknown-linux-gnu; sum=2b428396f12572d4429cf210ca234dd599a33b3af0958a4d5ed569d63e3f344f;; \
      arm64) triple=aarch64-unknown-linux-gnu; sum=1ae72b4718729e2ccc4f1ae2c6d1e531ca8467800e0546e9130b3886023a60ab;; \
      *) echo "no pinned uv for $(dpkg --print-architecture)" >&2; exit 1;; \
    esac; \
    python3 -c "import sys, urllib.request; urllib.request.urlretrieve(sys.argv[1], '/tmp/uv.tar.gz')" \
      "https://github.com/astral-sh/uv/releases/download/${UV_VERSION}/uv-${triple}.tar.gz"; \
    echo "${sum}  /tmp/uv.tar.gz" | sha256sum -c -; \
    python3 -c "import sys, urllib.request; urllib.request.urlretrieve(sys.argv[1], '/tmp/uv-LICENSE-MIT')" \
      "https://raw.githubusercontent.com/astral-sh/uv/${UV_VERSION}/LICENSE-MIT"; \
    echo "860e3d7a86b84e6a7012c7a635fc64df475cebc6cce34dfeb73a5982ec58176c  /tmp/uv-LICENSE-MIT" | sha256sum -c -; \
    tar -xzf /tmp/uv.tar.gz -C /tmp; \
    install -m 0755 "/tmp/uv-${triple}/uv" /usr/local/bin/uv; \
    install -D -m 0644 /tmp/uv-LICENSE-MIT /usr/local/share/licenses/uv/LICENSE-MIT; \
    rm -rf /tmp/uv.tar.gz /tmp/uv-LICENSE-MIT "/tmp/uv-${triple}"; \
    uv --version

ENV UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    PATH=/opt/venv/bin:$PATH

WORKDIR /app

COPY core/meetings/services/meeting-api/pyproject.toml core/meetings/services/meeting-api/uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev --group production

# The shipped source (src/ on PYTHONPATH).
COPY core/meetings/services/meeting-api/src ./src

# The sealed contracts loaded BY PATH at import. Sources moved under core/ (the domains now live in
# core/); the in-image layout is UNCHANGED — placed under /app/ so the module walk-up
# (Path(__file__).resolve().parents → .../src/meeting_api/... → /app) still resolves
# `meetings/contracts/...` and `runtime/contracts/...`.
COPY core/meetings/contracts/invocation.v1/invocation.schema.json   ./meetings/contracts/invocation.v1/invocation.schema.json
COPY core/meetings/contracts/lifecycle.v1/lifecycle.schema.json     ./meetings/contracts/lifecycle.v1/lifecycle.schema.json
COPY core/meetings/contracts/webhook.v1/webhook.schema.json         ./meetings/contracts/webhook.v1/webhook.schema.json
COPY core/meetings/contracts/transcription-language.v1/catalog.json ./meetings/contracts/transcription-language.v1/catalog.json
COPY core/runtime/contracts/runtime.v1/runtime.schema.json          ./runtime/contracts/runtime.v1/runtime.schema.json
COPY core/runtime/contracts/schedule.v1/schedule.schema.json        ./runtime/contracts/schedule.v1/schedule.schema.json
# The meetings domain's route manifest: route_scopes.py reads, per route, the key scopes of the
# edge rows that reach it, from the same walk-up.
COPY core/meetings/routes.v1.json                                   ./meetings/routes.v1.json
# The meetings domain's MCP tool manifest, served at /.well-known/mcp-tools.json (same walk-up).
COPY core/meetings/mcp.tools.v1.json                                ./meetings/mcp.tools.v1.json

# An unprivileged user runs the service: it writes nothing outside /tmp, and reads its mounted keys
# through the group the deploy surfaces give it (compose's key one-shot, the chart's fsGroup).
RUN groupadd --system --gid 10001 vexa \
 && useradd --system --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin vexa
USER 10001:10001

EXPOSE 8080
# python -m meeting_api → create_app(real adapters) + the lifespan-driven background loops.
CMD ["python", "-m", "meeting_api"]
