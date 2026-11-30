# Extend mcp-proxy alpine with Node (npx) and SimpleFIN MCP dependencies.
# Pinned to the latest mcp-proxy release (see docker-compose build args / SETUP.md).
ARG MCP_PROXY_VERSION=v0.15.1
FROM ghcr.io/sparfenyuk/mcp-proxy:${MCP_PROXY_VERSION}-alpine

USER root

RUN apk add --no-cache nodejs npm curl

# SimpleFIN MCP server (stdio): official Python MCP SDK + httpx
ENV UV_PYTHON_PREFERENCE=only-system
RUN uv pip install --system "mcp>=1.2" httpx

COPY simplefin_mcp/ /app/simplefin_mcp/

RUN adduser -D -h /home/mcp -s /sbin/nologin mcp \
    && chown -R mcp:mcp /app/simplefin_mcp

ENV NPM_CONFIG_CACHE=/data/npm-cache
ENV HOME=/home/mcp

USER mcp
WORKDIR /home/mcp