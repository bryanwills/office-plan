# syntax=docker/dockerfile:1

# Multi-stage image: block/buzz agent toolchain for littlecreek k3s (buzz-acp -> buzz-agent).

ARG RUST_VERSION=1.98.1
FROM rust:${RUST_VERSION}-bookworm AS builder

ARG BUZZ_REF=main
ARG BUZZ_REPO=https://github.com/block/buzz.git

RUN apt-get update \
  && apt-get install -y --no-install-recommends git ca-certificates pkg-config libssl-dev \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /src
RUN git clone --depth 1 --branch "${BUZZ_REF}" "${BUZZ_REPO}" buzz \
  || git clone --depth 1 "${BUZZ_REPO}" buzz

WORKDIR /src/buzz
# rust-toolchain.toml in the repo pins channel 1.98.1; image ARG should match.
RUN cargo build --release -p buzz-acp -p buzz-agent -p buzz-cli -p buzz-dev-mcp

FROM debian:bookworm-slim AS runtime

RUN apt-get update \
  && apt-get install -y --no-install-recommends \
    ca-certificates \
    git \
    curl \
    bash \
    jq \
    ripgrep \
    python3 \
    openssh-client \
  && rm -rf /var/lib/apt/lists/*

ARG RUNTIME_UID=10001
ARG RUNTIME_GID=10001
RUN groupadd --gid "${RUNTIME_GID}" agent \
  && useradd --uid "${RUNTIME_UID}" --gid "${RUNTIME_GID}" --create-home --home-dir /home/agent --shell /bin/bash agent

COPY --from=builder /src/buzz/target/release/buzz-acp \
  /src/buzz/target/release/buzz-agent \
  /src/buzz/target/release/buzz \
  /src/buzz/target/release/buzz-dev-mcp \
  /usr/local/bin/

COPY entrypoint.sh /usr/local/bin/buzz-agent-runner-entrypoint
RUN chmod 0755 /usr/local/bin/buzz-agent-runner-entrypoint

ENV HOME=/home/agent
WORKDIR /workspace
USER agent

ENTRYPOINT ["/usr/local/bin/buzz-agent-runner-entrypoint"]