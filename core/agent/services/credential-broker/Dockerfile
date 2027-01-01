# syntax=docker/dockerfile:1
# credential-broker — the Connections credential broker (credential-broker.v1, ADR-0040).
# Build context: this directory (pyproject.toml + uv.lock + src/). The signer it verifies with is
# vendored into src/ (gate:fact-parity holds it to the contract's canonical copy), so nothing
# outside this directory enters the image.
# python:3.12-slim (Debian 13), pinned by digest; uv past its advisories (fixed in 0.11.15).
FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
# The pinned base's Debian packages lag trixie-security (OpenSSL, zstd); `apt-get upgrade` takes the
# archive's fixes without moving the base.
RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/*

# Download the pinned uv release with Python and verify it before installing the binary or notice.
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
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/src \
    PATH=/opt/venv/bin:$PATH

WORKDIR /app

COPY pyproject.toml uv.lock ./
# --no-dev: pytest and jsonschema are host-side test tooling, not runtime dependencies.
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

COPY src ./src

# An unprivileged user owns the one writable path. The deploy surfaces mount the state volume
# there and the role and store keys read-only from a secret; the root filesystem can be read-only.
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin broker \
 && mkdir -p /state && chown 10001:10001 /state && chmod 0700 /state
USER 10001
VOLUME ["/state"]

EXPOSE 8100
# --no-access-log: the OAuth callback's query string carries the consent code and state.
CMD ["uvicorn", "credential_broker.main:app", "--host", "0.0.0.0", "--port", "8100", "--no-access-log"]
