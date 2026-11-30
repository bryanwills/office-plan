#!/usr/bin/env bash
# Renew Tailscale TLS cert for Traefik (monthly cron on netcup).
set -euo pipefail

CERT_DIR="${CERT_DIR:-/opt/stacks/traefik/dynamic/certs}"
DOMAIN="${DOMAIN:-netcup-gateway.taild5c0d3.ts.net}"

mkdir -p "$CERT_DIR"
tailscale cert \
  --cert-file "$CERT_DIR/netcup-gateway.crt" \
  --key-file "$CERT_DIR/netcup-gateway.key" \
  "$DOMAIN"
chmod 600 "$CERT_DIR/netcup-gateway.key"
echo "Renewed $DOMAIN cert in $CERT_DIR"