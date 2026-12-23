# syntax=docker/dockerfile:1
# agent-worker: the throwaway workspace every agent Job runs in.
# Based on the nexus-dev image from the Nexus Jobs MVP (Node, Python, git, gh, OpenCode),
# plus gitleaks, global git hooks, and the shared AGENTS/SOUL/DESIGN files.
# Built by .github/workflows/agent-worker.yml -> ghcr.io/bryanwills/agent-worker:sha-<short>
# This image is public. Never bake private skills, keys or tokens into it.
# Node 24 because bryanwills/mealforge requires node >=24 and pnpm 10.
FROM node:24-bookworm

# Pin both. Bump on purpose, never float. Check the latest with:
#   npm view opencode-ai version
#   gh api repos/gitleaks/gitleaks/releases/latest --jq .tag_name
ARG OPENCODE_VERSION=CHANGE_ME_PIN_IN_PHASE_3
ARG GITLEAKS_VERSION=8.28.0
ARG TARGETARCH=amd64

RUN apt-get update && apt-get install -y --no-install-recommends \
      git curl ca-certificates jq ripgrep build-essential python3 python3-pip python3-venv \
    && curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg \
         -o /usr/share/keyrings/githubcli-archive-keyring.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" \
         > /etc/apt/sources.list.d/github-cli.list \
    && apt-get update && apt-get install -y --no-install-recommends gh \
    && rm -rf /var/lib/apt/lists/*

RUN npm install -g "opencode-ai@${OPENCODE_VERSION}" pnpm@10 && npm cache clean --force

RUN curl -fsSL "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz" \
      | tar -xz -C /usr/local/bin gitleaks \
    && gitleaks version

# Shared config, read-only at runtime. worker.sh copies it into $HOME (an emptyDir).
COPY gitleaks.toml /etc/gitleaks/gitleaks.toml
COPY git-hooks/ /etc/git-hooks/
COPY opencode/ /etc/opencode/
COPY AGENTS.md SOUL.md DESIGN.md /etc/opencode/
RUN chmod 0755 /etc/git-hooks/* \
    && git config --system core.hooksPath /etc/git-hooks \
    && git config --system init.defaultBranch main

# uid 1000 already exists as "node"; rename to dev to match nexus-dev.
RUN usermod -l dev -d /home/dev -m node && groupmod -n dev node
COPY --chmod=0755 worker.sh /usr/local/bin/agent-worker
USER dev
WORKDIR /home/dev
ENV HOME=/home/dev
ENTRYPOINT ["/usr/local/bin/agent-worker"]
