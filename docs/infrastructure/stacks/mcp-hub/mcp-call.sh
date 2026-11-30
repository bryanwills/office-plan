#!/usr/bin/env bash
# Call one MCP tool through the hub: ./mcp-call.sh <server> <tool> [json-args]   (./mcp-call.sh <server> --list for tools)
set -euo pipefail
cd "$(dirname "$0")"
TOKEN=$(grep ^MCP_PROXY_AUTH_TOKEN= .env | cut -d= -f2)
B="http://100.90.171.127:8096/servers/$1/mcp"
H=(-H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream")
hdr=$(mktemp); trap "rm -f $hdr" EXIT
curl -s -m 120 -D "$hdr" "${H[@]}" "$B" -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"initialize\",\"params\":{\"protocolVersion\":\"2025-06-18\",\"capabilities\":{},\"clientInfo\":{\"name\":\"mcp-call\",\"version\":\"1\"}}}" >/dev/null
sid=$(grep -i "^mcp-session-id:" "$hdr" | cut -d" " -f2 | tr -d "\r")
curl -s "${H[@]}" -H "Mcp-Session-Id: $sid" "$B" -d "{\"jsonrpc\":\"2.0\",\"method\":\"notifications/initialized\"}" >/dev/null
if [ "${2:-}" = "--list" ]; then body="{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/list\"}"
else body="{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/call\",\"params\":{\"name\":\"$2\",\"arguments\":${3:-{\}}}}"; fi
curl -s -m 180 "${H[@]}" -H "Mcp-Session-Id: $sid" "$B" -d "$body" | sed -n "s/^data: //p;/^{/p"
