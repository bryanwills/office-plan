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

Gmail is served by the `google` server (workspace-mcp). The separate `gmail` server (`@gongrzhe/server-gmail-autoauth-mcp`) was removed on 2026-11-30: its token was dead and it duplicated `google`.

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

## (b) Google (Gmail, Drive, Calendar, Docs, Sheets, Tasks via the `google` server)

**Status 2026-11-30:** done and working for `bryanwi09@gmail.com`. Credentials live in `/opt/stacks/mcp-hub/data/google-workspace/bryanwi09@gmail.com.json` (never commit).

What actually ran, in order. Steps 1, 2 and 5 run **on netcup** (`ssh 152.53.82.233`); steps 3 and 4 run **on the Mac**.

1. Load the existing Desktop OAuth client (project `ai-development-500401`, shared with Hermes) into `.env` without printing it:

```bash
cd /opt/stacks/mcp-hub && python3 - <<'PY'
import json, re
c = json.load(open("/home/bryan/.gmail-mcp/gcp-oauth.keys.json"))["installed"]
env = open(".env").read()
for k, v in {"GOOGLE_OAUTH_CLIENT_ID": c["client_id"], "GOOGLE_OAUTH_CLIENT_SECRET": c["client_secret"], "USER_GOOGLE_EMAIL": "bryanwi09@gmail.com"}.items():
    env = re.sub(rf"^{k}=.*$", f"{k}={v}", env, flags=re.M) if re.search(rf"^{k}=", env, re.M) else env + f"\n{k}={v}\n"
open(".env", "w").write(env)
PY
chmod 600 .env && docker compose up -d --force-recreate
```

2. Ask the `google` server for a login link (prints the Google URL):

```bash
./mcp-call.sh google start_google_auth '{"service_name":"Google Drive","user_google_email":"bryanwi09@gmail.com"}'
```

3. On the Mac, open a tunnel to the callback (leave it running): `ssh -L 8000:127.0.0.1:8000 152.53.82.233`
4. Open the URL from step 2 in the Mac browser, sign in, accept the "unverified app" warning (Advanced, then continue), select all scopes. The page says authentication succeeded.
5. Verify: `ls data/google-workspace/` shows `bryanwi09@gmail.com.json`, and `./mcp-call.sh google list_calendars '{"user_google_email":"bryanwi09@gmail.com"}'` returns calendars.

**Why the hub uses host networking:** workspace-mcp's OAuth callback listens on `localhost:8000` inside its process. A published Docker port cannot reach a loopback-only listener, so the container runs with `network_mode: host` and mcp-proxy binds to the Tailscale IP only.

**Keep it from expiring:** in Google Cloud Console (project `ai-development-500401`), Google Auth Platform, Audience: if Publishing status is "Testing", refresh tokens expire after 7 days (this is what broke the older Gmail token with `invalid_grant`). Click "Publish app" to move it to "In production". Personal use with an unverified app is fine; you will keep seeing the warning screen at login only.

**Enabled APIs needed** (Google Auth Platform does not enable them for you): APIs and Services, Library: Gmail API, Google Drive API, Google Calendar API, Google Docs API, Google Sheets API, Tasks API. If a tool returns "API has not been used in project ... or it is disabled", enable that API and retry.

`mcp-call.sh` (in this folder and on netcup) calls any hub tool from the shell: `./mcp-call.sh <server> --list` or `./mcp-call.sh <server> <tool> '<json-args>'`.

## (c) SimpleFIN

**DISABLED 2026-11-30 at Bryan's request: balances must not be shown anywhere.** The access URL stays in `.env`, but the `simplefin` server is removed from `servers.json` (definition kept in `servers.simplefin-disabled.json`) and the command center never fetches or displays finances. To re-enable later, merge that entry back into `servers.json`, restart the hub, and re-enable the finances cache in `command-center/app/main.py` (only after Bryan asks).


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