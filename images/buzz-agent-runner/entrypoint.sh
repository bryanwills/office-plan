#!/usr/bin/env bash
set -euo pipefail

# Buzz agent runner: uses the buzz CLI as the agent entrypoint.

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

if [[ -n "${BUZZ_PERSONA_FILE:-}" && -f "${BUZZ_PERSONA_FILE}" ]]; then
  echo "entrypoint: persona file set: ${BUZZ_PERSONA_FILE}"
fi

# Never log any part of the private key. Log only where it came from.
# (Deriving the npub would need a secp256k1 library the image does not ship.)
echo "entrypoint: private key loaded from ${key_source}; starting buzz agent process"

# Run the Python agent loop that uses buzz-cli for relay communication
exec python3 /usr/local/bin/buzz-agent.py "$@"
