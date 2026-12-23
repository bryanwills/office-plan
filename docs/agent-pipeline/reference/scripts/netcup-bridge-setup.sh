#!/usr/bin/env bash
# Run on netcup:  ssh netcup "RUNNER_TAG=sha-xxxxxxx CHIEF_PUBKEY_HEX=<hex> bash -s" < netcup-bridge-setup.sh
# Creates the bridge's own Buzz identity inside the relay container, adds it as a relay member,
# and writes /opt/stacks/nexus-bridge/.env (mode 600). Prints only the PUBLIC key.
set -euo pipefail
: "${RUNNER_TAG:?set RUNNER_TAG}" "${CHIEF_PUBKEY_HEX:?set CHIEF_PUBKEY_HEX}"
DIR=/opt/stacks/nexus-bridge
COMPOSE=/opt/stacks/buzz/deploy/compose
sudo mkdir -p "$DIR" && sudo chown "$USER" "$DIR"
umask 077
if [ ! -f "$DIR/.env" ]; then
  keys="$(cd "$COMPOSE" && ./netcup.sh exec -T relay /usr/local/bin/buzz-admin generate-key)"
  pub="$(printf '%s\n' "$keys" | awk '/^Public key:/{print $3}')"
  sec="$(printf '%s\n' "$keys" | awk '/^Secret key:/{print $3}')"
  unset keys
  [ -n "$pub" ] && [ -n "$sec" ] || { echo "could not parse generate-key output"; exit 1; }
  cat > "$DIR/.env" <<ENV
TS_IP=$(tailscale ip -4 | head -1)
RUNNER_TAG=${RUNNER_TAG}
BUZZ_PRIVATE_KEY=${sec}
CHIEF_PUBKEY_HEX=${CHIEF_PUBKEY_HEX}
BRIDGE_TOKEN=$(openssl rand -hex 32)
BRIDGE_PUBKEY_HEX=${pub}
ENV
  unset sec
  (cd "$COMPOSE" && ./netcup.sh exec -T relay /usr/local/bin/buzz-admin add-member --pubkey "$pub")
fi
chmod 600 "$DIR/.env"
echo "bridge pubkey (public, safe to share): $(grep '^BRIDGE_PUBKEY_HEX=' "$DIR/.env" | cut -d= -f2)"
echo "bridge URL: http://$(grep '^TS_IP=' "$DIR/.env" | cut -d= -f2):8097/mcp"
