# MCP hub on netcup

Expose stdio MCP servers over **Streamable HTTP** for Nexus and other agents. The hub
binds only to the netcup Tailscale address (`100.90.171.127:8096`), not Traefik.

Stack path on the VPS: `/opt/stacks/mcp-hub/` (copy from this repo folder).

Proxy image: `ghcr.io/sparfenyuk/mcp-proxy:v0.15.1-alpine` (pinned in `Dockerfile`).

Per-server secrets that are not in `servers.json` rely on **`--pass-environment`**: child
processes inherit container env from `.env` (for example `SIMPLEFIN_ACCESS_URL`,
`GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, `USER_GOOGLE_EMAIL`).
`MCP_PROXY_AUTH_TOKEN` is stripped from children by design.

## (a) Deploy

On the Mac, sync the stack:

```bash
rsync -av --exclude data --exclude .env \
  office-plan/docs/infrastructure/stacks/mcp-hub/ \
  bryan@152.53.82.233:/opt/stacks/mcp-hub/
```

On netcup:

```bash
cd /opt/stacks/mcp-hub
cp .env.example .env
TOKEN="$(openssl rand -hex 32)"
sed -i "s/^MCP_PROXY_AUTH_TOKEN=.*/MCP_PROXY_AUTH_TOKEN=${TOKEN}/" .env
chmod 600 .env
```

Gmail MCP tokens (Hermes already uses these on the VPS):

```bash
mkdir -p /opt/stacks/mcp-hub/data/gmail-mcp
cp /home/bryan/.gmail-mcp/gcp-oauth.keys.json \
   /home/bryan/.gmail-mcp/credentials.json \
   /opt/stacks/mcp-hub/data/gmail-mcp/
chmod 600 /opt/stacks/mcp-hub/data/gmail-mcp/*
```

Build and start:

```bash
cd /opt/stacks/mcp-hub
mkdir -p data/{memory,npm-cache,google-workspace,mcp-auth}
docker compose up -d --build
```

Verify (from a machine on Tailscale; use your token from `.env`):

```bash
export TOKEN="$(grep '^MCP_PROXY_AUTH_TOKEN=' /opt/stacks/mcp-hub/.env | cut -d= -f2-)"
curl -fsS -H "Authorization: Bearer ${TOKEN}" \
  http://100.90.171.127:8096/healthz
curl -fsS -H "Authorization: Bearer ${TOKEN}" \
  http://100.90.171.127:8096/status | python3 -m json.tool
```

Optional MCP probe (Streamable HTTP; session headers vary by client):

```bash
curl -fsS -H "Authorization: Bearer ${TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' \
  http://100.90.171.127:8096/servers/time/mcp
```

## (b) Google Drive / Calendar / Docs / Sheets / Tasks (`google` server)

Project: **ai-development-500401** (same Desktop OAuth client as Gmail MCP).

1. In [Google Cloud Console](https://console.cloud.google.com/apis/library?project=ai-development-500401),
   enable: Google Drive, Calendar, Docs, Sheets, Tasks, and People APIs (Contacts is bundled with People).

2. **OAuth consent screen**: add scopes for those APIs. Keep the app in **Testing** with
   `bryanwi09@gmail.com` as a test user.

   **Tradeoff**: Testing-mode refresh tokens expire after **7 days** unless you publish the app.
   Publishing as an **internal** or unverified production app removes the 7-day limit but
   may require admin review for sensitive scopes. For a single-user hub, publishing to
   production with only yourself as a user is the usual fix.

3. Reuse the Desktop client from `gcp-oauth.keys.json` (do not print secrets):

```bash
jq -r '
  .installed | "GOOGLE_OAUTH_CLIENT_ID=\(.client_id)\nGOOGLE_OAUTH_CLIENT_SECRET=\(.client_secret)"
' /opt/stacks/mcp-hub/data/gmail-mcp/gcp-oauth.keys.json >> /opt/stacks/mcp-hub/.env
echo 'USER_GOOGLE_EMAIL=bryanwi09@gmail.com' >> /opt/stacks/mcp-hub/.env
chmod 600 /opt/stacks/mcp-hub/.env
docker compose -f /opt/stacks/mcp-hub/docker-compose.yml up -d
```

4. **One-time login** (stdio OAuth callback on port 8000 inside the container):

On the Mac, in one terminal:

```bash
ssh -L 8000:127.0.0.1:8000 bryan@152.53.82.233
```

Trigger auth from Nexus or any MCP client: call any `google` tool, or a
`start_google_auth`-style tool if exposed. Open the printed URL on the Mac, approve with
`bryanwi09@gmail.com`. Tokens land in `/opt/stacks/mcp-hub/data/google-workspace/`.

Verify: list Drive files via a `google` tool.

Compose already sets `GOOGLE_OAUTH_REDIRECT_URI=http://localhost:8000/oauth2callback`,
`WORKSPACE_MCP_PORT=8000`, `MCP_SINGLE_USER_MODE=1`, and `WORKSPACE_MCP_CREDENTIALS_DIR=/data/google-workspace`.

## (c) SimpleFIN

1. Open [https://beta-bridge.simplefin.org](https://beta-bridge.simplefin.org) (confirm the
   current bridge URL if this changes).
2. Connect banks and create a **setup token** (single-use).

On netcup:

```bash
cd /opt/stacks/mcp-hub
chmod 700 simplefin-claim.sh
./simplefin-claim.sh
docker compose up -d --build
```

Verify with the `simplefin` server: `list_accounts` tool via Nexus or the HTTP endpoint.

## (d) Nexus iOS

Settings → Abilities → Plugins: add each backend:

| Server   | Streamable HTTP URL |
| -------- | ------------------- |
| memory   | `http://100.90.171.127:8096/servers/memory/mcp` |
| gmail    | `http://100.90.171.127:8096/servers/gmail/mcp` |
| google   | `http://100.90.171.127:8096/servers/google/mcp` |
| simplefin| `http://100.90.171.127:8096/servers/simplefin/mcp` |
| fetch    | `http://100.90.171.127:8096/servers/fetch/mcp` |
| time     | `http://100.90.171.127:8096/servers/time/mcp` |

Or use **Import from hub** if Nexus supports hub discovery on your build.

**Bearer token**: same `MCP_PROXY_AUTH_TOKEN` as in `.env` on the server.

Alternate host header (MagicDNS): `http://netcup.taild5c0d3.ts.net:8096/servers/<name>/mcp`

## (e) Other connectors and remote MCP

Claude.ai **Connectors** are authorized to Anthropic; you cannot reuse those tokens on your
own hub. For vendor-hosted MCP endpoints, add a named server that wraps `mcp-remote`:

```json
"todoist": {
  "command": "npx",
  "args": ["-y", "mcp-remote", "https://ai.todoist.net/mcp"],
  "transportType": "stdio"
}
```

Known remote MCP URLs (verify before relying on them):

- Todoist: `https://ai.todoist.net/mcp`
- Hugging Face: `https://huggingface.co/mcp`

`mcp-remote` caches OAuth artifacts under `~/.mcp-auth`; the compose file mounts
`./data/mcp-auth` at `/home/mcp/.mcp-auth`. If a remote OAuth callback needs a local port,
use the same `ssh -L <port>:127.0.0.1:<port>` pattern as Google Workspace.

After editing `servers.json`:

```bash
docker compose up -d
```

## (f) Security notes

- **Network**: published only on Tailscale IP `100.90.171.127`, not `0.0.0.0` on the public interface.
- **Auth**: every HTTP route requires `Authorization: Bearer <MCP_PROXY_AUTH_TOKEN>`.
- **SimpleFIN**: read-only tools only; no payment or write APIs.
- **Gmail / google**: can send email and modify Workspace data; Nexus and agents should ask before sending mail or making destructive changes.

## (g) Troubleshooting

| Symptom | What to check |
| ------- | ------------- |
| `403` / host errors | Client must send `Host: 100.90.171.127:8096` (or MagicDNS name). `--allowed-host` entries must match. |
| `401` on all routes | Wrong or missing Bearer token; healthcheck also needs the token. |
| Gmail server fails | `data/gmail-mcp/{gcp-oauth.keys.json,credentials.json}` present and readable inside the container at `/home/mcp/.gmail-mcp/`. |
| Google OAuth loop | SSH tunnel to `127.0.0.1:8000` on the VPS; `GOOGLE_OAUTH_REDIRECT_URI` must stay `http://localhost:8000/oauth2callback`. |
| SimpleFIN errors | Re-run `simplefin-claim.sh` with a **new** setup token; confirm `SIMPLEFIN_ACCESS_URL` in `.env`. |
| Slow first tool call | `npx` / `uvx` cold start; wait for npm/uv caches under `data/npm-cache`. |
| Named server missing in `/status` | Spawn error for that binary; `docker compose logs mcp-hub` and fix `servers.json`. |

Logs:

```bash
cd /opt/stacks/mcp-hub
docker compose logs -f mcp-hub
```