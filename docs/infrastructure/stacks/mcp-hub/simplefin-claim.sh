#!/usr/bin/env bash
# Run on netcup in /opt/stacks/mcp-hub. Claims a SimpleFIN setup token into .env.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${ROOT}/.env"

umask 077

if [[ ! -f "${ENV_FILE}" ]]; then
  echo "Missing ${ENV_FILE}. Copy .env.example and set MCP_PROXY_AUTH_TOKEN first." >&2
  exit 1
fi

echo -n "SimpleFIN setup token: " >&2
read -rs TOKEN
echo >&2

if [[ -z "${TOKEN}" ]]; then
  echo "Empty token." >&2
  exit 1
fi

CLAIM_URL="$(printf '%s' "${TOKEN}" | base64 --decode 2>/dev/null || true)"
if [[ -z "${CLAIM_URL}" || "${CLAIM_URL}" != http* ]]; then
  echo "Token did not decode to a claim URL." >&2
  exit 1
fi

ACCESS_URL="$(curl -fsS -X POST "${CLAIM_URL}")"
if [[ -z "${ACCESS_URL}" || "${ACCESS_URL}" != http* ]]; then
  echo "Claim failed. Setup tokens are single-use; create a new one at the bridge." >&2
  exit 1
fi

TMP="$(mktemp)"
chmod 600 "${TMP}"
grep -v '^SIMPLEFIN_ACCESS_URL=' "${ENV_FILE}" >"${TMP}" || true
printf 'SIMPLEFIN_ACCESS_URL=%s\n' "${ACCESS_URL}" >>"${TMP}"
mv "${TMP}" "${ENV_FILE}"
chmod 600 "${ENV_FILE}"

echo "SimpleFIN connected."
echo "Restart the hub: cd /opt/stacks/mcp-hub && docker compose up -d --build"