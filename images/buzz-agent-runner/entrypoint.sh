#!/usr/bin/env bash
set -euo pipefail

# Buzz ACP harness spawning buzz-agent (see block/buzz crates/buzz-acp and buzz-agent READMEs).

export BUZZ_RELAY_URL="${BUZZ_RELAY_URL:-}"
export BUZZ_ACP_AGENT_COMMAND="${BUZZ_ACP_AGENT_COMMAND:-buzz-agent}"
# buzz-agent is a zero-arg ACP runtime; empty args means buzz-acp does not set BUZZ_ACP_AGENT_ARGS.
unset BUZZ_ACP_AGENT_ARGS

export BUZZ_ACP_MCP_COMMAND="${BUZZ_ACP_MCP_COMMAND:-/usr/local/bin/buzz-dev-mcp}"
export BUZZ_ACP_RESPOND_TO="${BUZZ_ACP_RESPOND_TO:-owner-only}"

export BUZZ_AGENT_PROVIDER="${BUZZ_AGENT_PROVIDER:-openai}"
export OPENAI_COMPAT_BASE_URL="${OPENAI_COMPAT_BASE_URL:-}"
export OPENAI_COMPAT_API_KEY="${OPENAI_COMPAT_API_KEY:-ollama}"
export OPENAI_COMPAT_API="${OPENAI_COMPAT_API:-chat}"

if [[ -n "${BUZZ_PRIVATE_KEY_FILE:-}" && -f "${BUZZ_PRIVATE_KEY_FILE}" ]]; then
  export BUZZ_PRIVATE_KEY="$(tr -d '\n' < "${BUZZ_PRIVATE_KEY_FILE}")"
fi

if [[ -z "${BUZZ_PRIVATE_KEY:-}" ]]; then
  echo "entrypoint: BUZZ_PRIVATE_KEY (or BUZZ_PRIVATE_KEY_FILE) is required" >&2
  exit 1
fi

if [[ -n "${BUZZ_PERSONA_FILE:-}" && -f "${BUZZ_PERSONA_FILE}" ]]; then
  export BUZZ_AGENT_SYSTEM_PROMPT_FILE="${BUZZ_AGENT_SYSTEM_PROMPT_FILE:-${BUZZ_PERSONA_FILE}}"
fi

role="${BUZZ_AGENT_ROLE:-worker}"
case "${role}" in
  chief)
    export OPENAI_COMPAT_MODEL="${OPENAI_COMPAT_MODEL:-${MODEL_PLANNER:-}}"
    export BUZZ_AGENT_MAX_ROUNDS="${BUZZ_AGENT_MAX_ROUNDS:-${BUZZ_AGENT_MAX_ROUNDS_CHIEF:-32}}"
    ;;
  worker)
    export OPENAI_COMPAT_MODEL="${OPENAI_COMPAT_MODEL:-${MODEL_WORKER:-}}"
    export BUZZ_AGENT_MAX_ROUNDS="${BUZZ_AGENT_MAX_ROUNDS:-${BUZZ_AGENT_MAX_ROUNDS_WORKER:-24}}"
  # TODO: wire MODEL_FAST (qwen3.5:9b) when buzz-agent or buzz-acp exposes a separate fast-model env for heartbeats.
    ;;
  *)
    echo "entrypoint: unknown BUZZ_AGENT_ROLE=${role}" >&2
    exit 1
    ;;
esac

export BUZZ_AGENT_REQUIRE_REPLY="${BUZZ_AGENT_REQUIRE_REPLY:-1}"

if [[ -z "${OPENAI_COMPAT_MODEL:-}" ]]; then
  echo "entrypoint: OPENAI_COMPAT_MODEL (or MODEL_PLANNER/MODEL_WORKER) is required" >&2
  exit 1
fi

exec /usr/local/bin/buzz-acp "$@"