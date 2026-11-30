# Command center (Tailscale)

Local-first desk and wall dashboard for Bryan: care timers, focus sessions,
calendar, mail, tasks, finances, stack health, and a spoken morning brief.
Served only on the Tailscale network via Traefik at
`https://netcup-gateway.taild5c0d3.ts.net`.

This stack is **not** Marvel or Iron Man branding: plain greetings, original HUD
layout, ND-first care prompts.

## Layout

| Path | Role |
| ---- | ---- |
| `app/` | FastAPI backend, source fetchers, SQLite |
| `static/` | Desk (`/`) and wall (`/wall`) UI |
| `traefik-command-center.yml` | Traefik file provider route (copy to VPS) |
| `SETUP.md` | netcup deploy steps |

## API

JSON API on the same host: `GET /api/summary`, `POST /api/care`, `POST /api/focus`,
`GET/PUT /api/care/settings`, `GET /api/wall`, `GET /api/brief`, `GET /api/brief.mp3`,
`GET /healthz`. See `app/main.py` for the contract.

## Data

SQLite under `/data` (bind mount `./data` in compose): care log, focus sessions,
reminder intervals.

## Docs

- Product direction: `docs/infrastructure/openjarvis-command-center.md`
- MCP hub: `docs/infrastructure/stacks/mcp-hub/SETUP.md`
- Raspberry Pi wall: `raspberry-pi-wall.md`