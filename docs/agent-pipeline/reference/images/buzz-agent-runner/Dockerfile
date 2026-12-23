# syntax=docker/dockerfile:1

# Buzz agent toolchain: builds buzz-cli (the 'buzz' binary) for agent workloads.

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
# buzz-cli is the sole agent-facing binary; workspace toolchain.toml pins channel.
RUN cargo build --release -p buzz-cli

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
    python3-venv \
    openssh-client \
  && rm -rf /var/lib/apt/lists/*

ARG RUNTIME_UID=10001
ARG RUNTIME_GID=10001
RUN groupadd --gid "${RUNTIME_GID}" agent \
  && useradd --uid "${RUNTIME_UID}" --gid "${RUNTIME_GID}" --create-home --home-dir /home/agent --shell /bin/bash agent

COPY --from=builder /src/buzz/target/release/buzz /usr/local/bin/buzz

# Python deps for chief.py (Kubernetes client, GitHub App JWT, YAML) in a venv.
COPY requirements.txt /opt/chief/requirements.txt
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r /opt/chief/requirements.txt
ENV PATH=/opt/venv/bin:$PATH

COPY entrypoint.sh /usr/local/bin/buzz-agent-runner-entrypoint
COPY agent.py /usr/local/bin/buzz-agent.py
COPY chief.py /usr/local/bin/chief.py
RUN chmod 0755 /usr/local/bin/buzz-agent-runner-entrypoint /usr/local/bin/buzz-agent.py /usr/local/bin/chief.py

ENV HOME=/home/agent
WORKDIR /workspace
USER agent

ENTRYPOINT ["/usr/local/bin/buzz-agent-runner-entrypoint"]
