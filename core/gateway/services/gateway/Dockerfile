# syntax=docker/dockerfile:1
# Gateway (v0.12 P4) — the production edge: auth · routing · /ws fan-out.
#
# BUILD CONTEXT: THE REPOSITORY ROOT (root .dockerignore keeps it light), like meeting-api and
# agent-api. It was this service's own directory until the edge stopped owning its route table:
# `routes_manifest.py` assembles the table from each domain's `routes.v1.json`, read BY PATH at
# import, so the image must carry the manifests of the domains it fronts — and a narrow context
# cannot reach them. Same reason meeting-api builds from the root and COPYs the five sealed
# contract files it loads. A missing manifest is not a degraded gateway: the process refuses to
# start, which is correct and is exactly how this was found (compose stack, gateway unhealthy).
FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
# The pinned base's Debian packages lag trixie-security (OpenSSL, zstd); `apt-get upgrade` takes the
# archive's fixes without moving the base.
RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/*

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

# 1) Resolve + install the pinned dependency set from the lockfile (no project — package=false).
COPY core/gateway/services/gateway/pyproject.toml core/gateway/services/gateway/uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev --group production

# 3) The shipped source (src/ is on PYTHONPATH; the package is not pip-installed).
COPY core/gateway/services/gateway/src ./src

# 4) THE ROUTE MANIFESTS OF THE DOMAINS THIS EDGE FRONTS. Kept at their repo-relative paths so
#    `routes_manifest._repo_root()` — which walks up for core/gateway + core/meetings rather than
#    counting parents — resolves them exactly as it does in a checkout. One file per domain, listed
#    rather than globbed, for the same reason `manifest_paths()` is a map: a glob would silently
#    miss one whose service moved. A domain that adds a route changes only its own file here.
COPY core/gateway/services/gateway/routes.v1.json ./core/gateway/services/gateway/routes.v1.json
COPY core/meetings/routes.v1.json                 ./core/meetings/routes.v1.json
COPY core/gateway/services/mcp/routes.v1.json    ./core/gateway/services/mcp/routes.v1.json
COPY core/identity/routes.v1.json                 ./core/identity/routes.v1.json
COPY core/agent/routes.v1.json                    ./core/agent/routes.v1.json
COPY core/crm/routes.v1.json                      ./core/crm/routes.v1.json

# An unprivileged user runs the service: it writes nothing outside /tmp, and reads its mounted keys
# through the group the deploy surfaces give it (compose's key one-shot, the chart's fsGroup).
RUN groupadd --system --gid 10001 vexa \
 && useradd --system --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin vexa
USER 10001:10001

EXPOSE 8000
# python -m gateway → uvicorn gateway.adapters:app (HOST/PORT from env).
CMD ["python", "-m", "gateway"]
