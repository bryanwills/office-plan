#!/usr/bin/env bash
set -euo pipefail

# Buzz agent runner: loads the Nostr key, then runs the chief orchestrator (BUZZ_AGENT_ROLE=chief)
# or the legacy chat loop (anything else).

export BUZZ_RELAY_URL="${BUZZ_RELAY_URL:-}"

key_source="BUZZ_PRIVATE_KEY env var"
if [[ -n "${BUZZ_PRIVATE_KEY_FILE:-}" && -f "${BUZZ_PRIVATE_KEY_FILE}" ]]; then
  export BUZZ_PRIVATE_KEY="$(tr -d '\n' < "${BUZZ_PRIVATE_KEY_FILE}")"
  key_source="file ${BUZZ_PRIVATE_KEY_FILE}"
fi

if [[ -z "${BUZZ_PRIVATE_KEY:-}" ]]; then
  echo "entrypoint: BUZZ_PRIVATE_KEY (or BUZZ_PRIVATE_KEY_FILE) is required" >&2
  exit 1
fi

# Never log any part of the private key. Log only where it came from.
echo "entrypoint: private key loaded from ${key_source}"

if [[ "${BUZZ_AGENT_ROLE:-}" == "chief" && "${CHIEF_MODE:-orchestrator}" == "orchestrator" ]]; then
  exec python3 /usr/local/bin/chief.py "$@"
fi
exec python3 /usr/local/bin/buzz-agent.py "$@"
