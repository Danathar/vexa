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
ENV UV_PROJECT_ENVIRONMENT=/opt/venv PYTHONPATH=/app/src PATH=/opt/venv/bin:$PATH PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src ./src
# Runs as the stack service uid; the Helm pod asks for it (vexa.nonRootPodSecurityContext) and any
# uid OpenShift assigns works too: nothing here writes outside /tmp.
RUN groupadd --system --gid 10001 vexa \
 && useradd --system --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin vexa
USER 10001:10001
EXPOSE 8310
CMD ["python", "-m", "meeting_signals"]
