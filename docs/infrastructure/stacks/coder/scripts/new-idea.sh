#!/usr/bin/env bash
# Create a private GitHub repo and optional Coder workspace for a new idea.
# Usage: new-idea.sh <repo-name> [description] [--create]
set -euo pipefail

CREATE_WORKSPACE=0
REPO_NAME=""
DESCRIPTION="New project"

usage() {
  echo "Usage: $0 <repo-name> [description] [--create]" >&2
  exit 1
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --create)
      CREATE_WORKSPACE=1
      shift
      ;;
    -h|--help)
      usage
      ;;
    *)
      if [[ -z "$REPO_NAME" ]]; then
        REPO_NAME="$1"
      elif [[ "$DESCRIPTION" == "New project" ]]; then
        DESCRIPTION="$1"
      else
        usage
      fi
      shift
      ;;
  esac
done

[[ -n "$REPO_NAME" ]] || usage

if ! command -v gh >/dev/null 2>&1; then
  echo "gh CLI is required." >&2
  exit 1
fi

ROOT="$(mktemp -d)"
cleanup() { rm -rf "$ROOT"; }
trap cleanup EXIT

gh repo create "bryanwills/${REPO_NAME}" --private --description "$DESCRIPTION" --clone=false

git clone "https://github.com/bryanwills/${REPO_NAME}.git" "$ROOT"
cd "$ROOT"

cat > README.md <<EOF
# ${REPO_NAME}

${DESCRIPTION}

## Status

Scaffold created by \`new-idea.sh\`. See \`docs/implementation_plan.md\`.
EOF

cat > .gitignore <<'EOF'
.env
.env.*
!.env.example
node_modules/
dist/
.venv/
__pycache__/
*.pyc
.DS_Store
EOF

cat > AGENTS.md <<'EOF'
# Agent brief

## Goal

Describe the problem and the outcome you want in one short paragraph.

## Constraints

- Local AI only unless Bryan approves paid APIs.
- Prefer Tailscale-reachable services on the home lab.
- Keep secrets out of git.

## Commands

- Build:
- Test:
- Lint:

## Definition of done

- [ ] README explains how to run the project.
- [ ] Implementation plan milestones are met.
EOF

mkdir -p .devcontainer docs
cat > .devcontainer/devcontainer.json <<'EOF'
{
  "name": "nexus-dev",
  "image": "mcr.microsoft.com/devcontainers/base:ubuntu",
  "features": {
    "ghcr.io/devcontainers/features/node:1": {},
    "ghcr.io/devcontainers/features/python:1": {},
    "ghcr.io/devcontainers/features/github-cli:1": {}
  },
  "postCreateCommand": "corepack enable && pnpm -v || npm install -g pnpm",
  "containerEnv": {
    "OLLAMA_HOST": "http://100.73.71.29:11434",
    "OLLAMA_API_BASE": "http://100.73.71.29:11434",
    "OPENAI_BASE_URL": "http://100.73.71.29:11434/v1",
    "OPENAI_API_KEY": "ollama",
    "SEARXNG_URL": "http://100.73.71.29:8888"
  },
  "remoteUser": "vscode"
}
EOF

cat > docs/implementation_plan.md <<EOF
# Implementation plan

## Overview

${DESCRIPTION}

## Milestones

1. Scaffold and local run
2. Core feature
3. Tests and docs

## Notes

MCP hub and other tailnet services use bearer tokens in workspace env, not in this repo.
EOF

git add -A
git commit -m "chore: scaffold from new-idea.sh"
git push -u origin HEAD

REPO_URL="https://github.com/bryanwills/${REPO_NAME}"
CODER_CMD="coder create ${REPO_NAME} --template devcontainer-workspace --parameter repo_url=${REPO_URL}"

echo ""
echo "Repository: ${REPO_URL}"
echo ""
echo "Create a Coder workspace:"
echo "  ${CODER_CMD}"
echo ""

if [[ "$CREATE_WORKSPACE" -eq 1 ]]; then
  if ! command -v coder >/dev/null 2>&1; then
    echo "coder CLI not found. Install from https://coder.com/install.sh" >&2
  elif coder whoami >/dev/null 2>&1; then
    coder create "${REPO_NAME}" --template devcontainer-workspace --parameter "repo_url=${REPO_URL}"
  else
    echo "coder CLI present but not logged in. Run: coder login" >&2
  fi
fi