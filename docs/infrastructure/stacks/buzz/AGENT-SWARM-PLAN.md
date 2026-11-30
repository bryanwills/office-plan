# Buzz agent swarm on local AI (plan)

**Implementation checklist and commands:** [implementation_plan.md](implementation_plan.md)

**Status:** Proposed 2026-11-29 (Claude Code). Nothing below is deployed yet except the relay fixes listed under "Done".
**Goal:** a chief-of-staff agent plus worker agents in Buzz that take a project idea, plan it, and work on it overnight, using only Bryan's own Ollama models (no paid APIs).

---

## Constraints (from Bryan, do not re-litigate)

- **Local AI only.** Every agent uses Ollama on ai-nuc (`http://100.73.71.29:11434`). No Anthropic, OpenAI or OpenRouter keys.
- **Stateless compute, stateful data.** The relay, Postgres, Redis and MinIO stay on netcup (Docker Compose). Agent workers are stateless and run on the littlecreek k3s cluster via Argo CD, shaped like the Azure AKS setup at work.
- **Approval-gated.** Agents propose a plan in a channel; Bryan approves before execution. Agents never push to `main`, merge, or take external actions without approval.

## Architecture

```
iPhone (Nexus app) ──plugin (MCP)──┐
Buzz desktop app ──────────────────┤
                                   ▼
            buzz.bryanwills.dev (netcup Traefik, TLS)
                                   │
                        buzz-prod relay (netcup, Compose)
                        Postgres / Redis / MinIO (stateful)
                                   ▲  wss, signed Nostr events
                                   │
     littlecreek k3s (Tailscale 100.85.240.30), namespace buzz-agents
       Deployment: chief-of-staff   (buzz-acp + buzz-agent, persona: planner)
       Deployment: worker x N       (buzz-acp + buzz-agent, persona: builder)
       emptyDir workspace per pod, git remote = OneDev / GitHub
                                   │  OpenAI-compatible HTTP over Tailscale
                                   ▼
             ai-nuc Ollama :11434 (RTX 3090 Ti eGPU)
             qwen3.8:27b for planning/coding, qwen3.5:9b for fast steps
```

## How agents reach the models

`buzz-agent` supports any OpenAI-compatible endpoint, and Ollama serves one at `/v1`:

```bash
BUZZ_AGENT_PROVIDER=openai
OPENAI_COMPAT_BASE_URL=http://100.73.71.29:11434/v1
OPENAI_COMPAT_API_KEY=ollama        # ignored by Ollama, must be non-empty
OPENAI_COMPAT_MODEL=qwen3.8:27b
```

Verified 2026-11-29: netcup reaches ai-nuc Ollama (`/api/version` 0.33.3) and littlecreek Argo (`:8081` 200) over Tailscale.

## Build steps (next sessions)

1. **Agent image.** The published `ghcr.io/block/buzz` image only has `buzz-relay`, `buzz-admin`, `buzz-pair-relay`, `buzz-acceptance`. Build `buzz-agent-runner` from the block/buzz source with `buzz-acp`, `buzz-agent`, `buzz-cli`, `buzz-dev-mcp`, plus git and common build tools. Push to a private registry (OneDev or GHCR private).
2. **Identities.** Generate one Nostr keypair per agent (`BUZZ_PRIVATE_KEY`), store as Kubernetes Secrets (sealed or created by hand, never in git), add each pubkey as a relay member from the desktop app.
3. **GitOps.** Manifests in a repo watched by Argo CD on littlecreek: Namespace, Secrets (external), ConfigMap (model + relay URL), two Deployments, NetworkPolicy allowing egress only to the relay, ai-nuc :11434 and the git remote. This is the AKS rehearsal: same objects, only the cluster changes.
4. **Personas.** Chief of staff: reads the `#projects` channel, turns an idea into a plan and task list, posts it for approval, then assigns tasks to workers. Workers: claim a task, work in a branch, post patches (NIP-34) and a summary for review.
5. **Nexus integration.** Small MCP server (Tailscale only) wrapping `buzz-cli`: `start_project`, `project_status`, `list_overnight_results`. Added in Nexus under Settings, Plugins.

## Risks and honest caveats

- Local 9B models were unreliable at long agent tool-calling on CPU (Hermes, 2026-08-30). The 3090 Ti and `qwen3.8:27b` should be much better, but expect to tune prompts and keep tasks small. Measure before trusting overnight runs.
- ai-nuc travels between home and work. When it is away, agents must fail safe (pause and post a status) instead of retrying forever.
- GPU contention: agents, Nexus chat and Kokoro voice share ai-nuc. Kokoro runs on CPU to avoid this.

## Done 2026-11-29

- Re-applied `compose.traefik.yml` on netcup. `https://buzz.bryanwills.dev/health` went from 502 to 200, and public `:3000` is closed again. Cause: the relay had been recreated without the override (`run.sh` does not include it).
- Found the dev compose stack (`/opt/stacks/buzz/docker-compose.yml`: keycloak, postgres, redis, minio, prometheus, adminer) running beside prod. Keycloak crash-loops (OOM at its 512 MB limit). Nothing else uses this stack (checked docmost and pg connections). Bryan approved stopping it; still to run: `cd /opt/stacks/buzz && docker compose -f docker-compose.yml stop`.
- Noticed: `docmost-redis` and `affine_redis` both answer to the alias `redis` on the shared `proxy` network, so docmost and affine can resolve each other's Redis. Fix later by pointing each app at its container name.
