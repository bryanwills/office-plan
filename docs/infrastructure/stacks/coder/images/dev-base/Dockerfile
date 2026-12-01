# syntax=docker/dockerfile:1
FROM ubuntu:24.04

ARG DEBIAN_FRONTEND=noninteractive
ARG CODER_UID=1000
ARG CODER_USER=coder

RUN apt-get update \
  && apt-get install -y --no-install-recommends \
    build-essential \
    ca-certificates \
    curl \
    git \
    gnupg \
    htop \
    jq \
    openssh-client \
    python3 \
    python3-pip \
    python3-venv \
    ripgrep \
    sudo \
    tmux \
    unzip \
    wget \
    zsh \
    fd-find \
  && ln -sf /usr/bin/fdfind /usr/local/bin/fd \
  && rm -rf /var/lib/apt/lists/*

# GitHub CLI (official apt repo)
RUN mkdir -p -m 755 /etc/apt/keyrings \
  && curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg \
    | tee /etc/apt/keyrings/githubcli-archive-keyring.gpg > /dev/null \
  && chmod go+r /etc/apt/keyrings/githubcli-archive-keyring.gpg \
  && echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" \
    > /etc/apt/sources.list.d/github-cli.list \
  && apt-get update \
  && apt-get install -y --no-install-recommends gh \
  && rm -rf /var/lib/apt/lists/*

# Node.js LTS (NodeSource)
RUN curl -fsSL https://deb.nodesource.com/setup_lts.x | bash - \
  && apt-get install -y --no-install-recommends nodejs \
  && npm install -g pnpm \
  && rm -rf /var/lib/apt/lists/*

# uv (Python) and pipx
RUN curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR="/usr/local/bin" sh \
  && pip3 install --no-cache-dir --break-system-packages pipx \
  && pipx ensurepath

ENV PATH="/root/.local/bin:${PATH}"

# Install system-wide so the non-root coder user can run it (root's ~/.local is not readable).
RUN PIPX_HOME=/opt/pipx PIPX_BIN_DIR=/usr/local/bin pipx install aider-chat

# OpenCode CLI (official install script; fallback: npm i -g opencode-ai)
# npm global install lands in /usr/bin, usable by every user (the install script targets ~/.opencode).
RUN npm install -g opencode-ai

# ubuntu:24.04 ships user "ubuntu" at uid 1000; remove it so coder can take uid 1000.
RUN (userdel -r ubuntu 2>/dev/null || true) \
  && groupadd -g "${CODER_UID}" "${CODER_USER}" \
  && useradd -m -u "${CODER_UID}" -g "${CODER_USER}" -s /bin/zsh "${CODER_USER}" \
  && echo "${CODER_USER} ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/"${CODER_USER}" \
  && chmod 0440 /etc/sudoers.d/"${CODER_USER}"

COPY skel/ /etc/skel/

RUN cp /etc/skel/.profile.d/nexus-ai.sh /etc/profile.d/nexus-ai.sh \
  && chmod 644 /etc/profile.d/nexus-ai.sh

USER ${CODER_USER}
WORKDIR /home/${CODER_USER}

ENV OLLAMA_HOST=http://100.73.71.29:11434 \
    OLLAMA_API_BASE=http://100.73.71.29:11434 \
    OPENAI_BASE_URL=http://100.73.71.29:11434/v1 \
    OPENAI_API_KEY=ollama \
    SEARXNG_URL=http://100.73.71.29:8888