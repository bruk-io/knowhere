# Not built into an image yet: build one from this before relying on it.
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app
# The image runs what was locked. Nothing is resolved or installed when a container starts.
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_SYNC=1

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

COPY entrypoint ./
COPY scripts/lib.sh ./scripts/
COPY src ./src
COPY tools ./tools

ENTRYPOINT ["./entrypoint"]
CMD ["run"]
