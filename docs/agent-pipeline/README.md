# Agent pipeline (Nexus idea to draft PRs on local AI)

Plan for turning the chatting Buzz agents into working ones: Nexus hands an idea to the chief of staff,
the chief researches, plans, asks Bryan to approve, spawns worker Jobs that build on the 3090 Ti models in
isolated workspaces, and reports results only. Status: plan, not deployed.

| File | What it is |
|---|---|
| [BUILD-PLAN.md](BUILD-PLAN.md) | Human-readable plan: decisions, phases, commands by host, verification, safety, open questions |
| [BUILD-PLAN.agent.md](BUILD-PLAN.agent.md) | Token-lean version for OpenCode |
| [KICKOFF-PROMPT.md](KICKOFF-PROMPT.md) | Paste into OpenCode on the MacBook Pro to start |
| [SOURCES.md](SOURCES.md) | Numbered source register |
| [templates/](templates/) | Reusable `AGENTS.md`, `SOUL.md`, `DESIGN.md` (repo copies plus a global copy in `~/.config/opencode/`) |
| [reference/](reference/) | Full file contents the phases copy into place (worker image, chief, manifests, bridge, scripts, CI) |

`reference/` mirrors the target paths in this repo, for example
`reference/images/agent-worker/worker.sh` becomes `images/agent-worker/worker.sh`.
Nothing under `docs/` is synced by Argo CD, so merging this folder deploys nothing.
