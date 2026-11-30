#!/usr/bin/env bash
# netcup wrapper for the Buzz prod stack. Always includes compose.traefik.yml so the relay
# stays behind Traefik and port 3000 is never published. Use this instead of run.sh here.
# Usage: ./netcup.sh up -d | ps | logs -f relay | pull | restart relay | down
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
exec docker compose -p buzz-prod --env-file .env -f compose.yml -f compose.traefik.yml "$@"
