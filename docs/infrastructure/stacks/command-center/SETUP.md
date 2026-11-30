# Command center on netcup

Tailscale-only HTTPS via Traefik file provider. Container joins external Docker
network `proxy` (same pattern as Buzz and Vaultwarden).

Stack path on the VPS: `/opt/stacks/command-center/`.

## 1. Sync from the repo

On the Mac:

```bash
rsync -av --exclude data --exclude .env \
  office-plan/docs/infrastructure/stacks/command-center/ \
  bryan@152.53.82.233:/opt/stacks/command-center/
```

## 2. Environment

On netcup:

```bash
cd /opt/stacks/command-center
cp .env.example .env
chmod 600 .env
```

Set `MCP_HUB_TOKEN` from the hub stack without printing it:

```bash
TOKEN="$(grep '^MCP_PROXY_AUTH_TOKEN=' /opt/stacks/mcp-hub/.env | cut -d= -f2-)"
sed -i "s/^MCP_HUB_TOKEN=.*/MCP_HUB_TOKEN=${TOKEN}/" .env
```

Confirm `USER_GOOGLE_EMAIL`, `OLLAMA_URL`, and weather coordinates as needed.

## 3. Build and run

```bash
cd /opt/stacks/command-center
mkdir -p data
docker compose up -d --build
docker compose ps
docker compose logs -f command-center
```

## 4. Traefik route and Tailscale cert

```bash
chmod 700 /opt/stacks/command-center/renew-cert.sh
sudo /opt/stacks/command-center/renew-cert.sh
sudo cp /opt/stacks/command-center/traefik-command-center.yml \
  /opt/stacks/traefik/dynamic/command-center.yml
```

Traefik loads `dynamic/*.yml` automatically. Reload if your Traefik setup requires it.

Monthly cert renewal (root crontab example):

```cron
0 3 1 * * /opt/stacks/command-center/renew-cert.sh
```

## 5. Verify

From a device on Tailscale:

```bash
curl -fsS https://netcup-gateway.taild5c0d3.ts.net/healthz
curl -fsS https://netcup-gateway.taild5c0d3.ts.net/api/summary | python3 -m json.tool
```

From a non-Tailscale network, the connection should be refused (Traefik
`ipAllowList` middleware).

Desk UI: `https://netcup-gateway.taild5c0d3.ts.net/`

Wall UI: `https://netcup-gateway.taild5c0d3.ts.net/wall`

## 6. Raspberry Pi wall

See `raspberry-pi-wall.md` for kiosk Chromium on a Pi on the same tailnet.