#!/usr/bin/env bash
set -euo pipefail

# Buzz agent runner: uses the buzz CLI as the agent entrypoint.

export BUZZ_RELAY_URL="${BUZZ_RELAY_URL:-}"

if [[ -n "${BUZZ_PRIVATE_KEY_FILE:-}" && -f "${BUZZ_PRIVATE_KEY_FILE}" ]]; then
  export BUZZ_PRIVATE_KEY="$(tr -d '\n' < "${BUZZ_PRIVATE_KEY_FILE}")"
fi

if [[ -z "${BUZZ_PRIVATE_KEY:-}" ]]; then
  echo "entrypoint: BUZZ_PRIVATE_KEY (or BUZZ_PRIVATE_KEY_FILE) is required" >&2
  exit 1
fi

if [[ -n "${BUZZ_PERSONA_FILE:-}" && -f "${BUZZ_PERSONA_FILE}" ]]; then
  echo "entrypoint: persona file set: ${BUZZ_PERSONA_FILE}"
fi

echo "entrypoint: starting buzz agent with key ending in ${BUZZ_PRIVATE_KEY: -8}"

# Run as buzz agent - listen for messages and execute tasks
exec buzz agents run "$@"
