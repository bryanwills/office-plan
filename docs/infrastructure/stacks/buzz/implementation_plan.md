# Buzz agent swarm implementation plan

**Master plan** for GitOps deployment of a chief-of-staff plus worker agents on littlecreek k3s, using local Ollama on ai-nuc only.

Related: [AGENT-SWARM-PLAN.md](AGENT-SWARM-PLAN.md), [SETUP.md](SETUP.md), [Argo CD lab](../argocd/SETUP.md).

---

## Goal and constraints

| Constraint | Detail |
|------------|--------|
| Local AI only | `OPENAI_COMPAT_BASE_URL=http://100.73.71.29:11434/v1`, no paid LLM APIs. |
| Stateless compute | Agent pods on k3s; relay, Postgres, Redis, MinIO stay on netcup Compose. |
| Approval-gated | Chief posts plan; Bryan approves before workers execute. No merge/push to `main`. |
| GitOps | Manifests in `github.com/bryanwills/office-plan`, Argo CD on littlecreek. |

Relay: `wss://buzz.bryanwills.dev` (netcup Traefik → prod relay). Cluster: littlecreek `100.85.240.30`, k3s v1.36, Argo CD namespace `argocd`.

---

## Current state (2026-11-29)

| Item | Status |
|------|--------|
| Relay Traefik fix | Done: `compose.traefik.yml` restored; `https://buzz.bryanwills.dev/health` 200 |
| Dev Buzz stack | Approved to stop; command not yet run on netcup |
| Nexus iOS + plugins | In progress; Kokoro TTS on ai-nuc `:8880` (CPU) |
| Agent GitOps manifests | In repo: `gitops/buzz-agents/`, image `images/buzz-agent-runner/` |
| CI image publish | Done 2026-12-20: `ghcr.io/bryanwills/buzz-agent-runner:latest` built and pushed. |
| Argo sync buzz-agents | Disabled until image + Secret exist |

---

## Architecture

```
iPhone (Nexus) ── MCP (future) ──┐
Buzz desktop ────────────────────┤
                                  v
              wss://buzz.bryanwills.dev (152.53.82.233:443)
                                  │
                    buzz-prod relay (netcup Docker)
                    Postgres / Redis / MinIO
                                  ^
                                  │ Nostr + WebSocket (BUZZ_RELAY_URL)
                                  │
        littlecreek k3s 100.85.240.30, ns buzz-agents
          Deployment chief-of-staff  (buzz-acp -> buzz-agent)
          StatefulSet worker x2      (distinct nsec per ordinal)
          emptyDir /workspace
                                  │
                                  │ HTTP OpenAI-compatible API (Tailscale)
                                  v
              ai-nuc Ollama :11434  (qwen3.8:27b / qwen3.5:9b)
```

---

## Phase 0: netcup cleanup (relay hygiene)

**Owner:** Bryan

- [ ] Stop dev Buzz stack (Keycloak OOM loop, unused):

```bash
cd /opt/stacks/buzz && docker compose -f docker-compose.yml stop
```

**Verify:** `docker ps` shows no keycloak/postgres from dev compose; prod `buzz-prod` still healthy.

- [x] `run.sh` replaced on netcup by `netcup.sh` (2026-11-29). Upstream `run.sh` is left untouched so `git pull` stays clean; the wrapper always passes `compose.yml` + `compose.traefik.yml` with project `buzz-prod`. Copy kept at `docs/infrastructure/stacks/buzz/netcup.sh`.

**Verify:** `./netcup.sh ps` lists the four `buzz-prod` containers; `curl -m 5 http://152.53.82.233:3000/health` times out.

- [x] Docmost/AFFiNE shared `redis` alias fixed (2026-11-29). Both apps resolved the bare name `redis` on the `proxy` network, which matched `docmost-redis` and `affine_redis`. Docmost now uses `REDIS_URL=redis://docmost-redis:6379`, AFFiNE uses `REDIS_SERVER_HOST=affine_redis`. Backups: `docker-compose.yml.bak-<timestamp>` in each stack directory.

**Verify:** `docker logs docmost | grep RedisModule` shows the connection established; `https://docmost.bryanwills.dev` and `https://affine.bryanwills.dev` return 200 (checked).

---

## Phase 1: restore cluster access

**Owner:** Claude Code (done 2026-11-29)

- [x] SSH to littlecreek. Tailscale IP `100.85.240.30:22` is intercepted by Tailscale SSH and denied by tailnet policy, so access is over the public IP: `ssh little-creek` (Mac `~/.ssh/config`: `HostName 38.45.65.66`, `User root`, `IdentityFile ~/.ssh/littlecreek`). The old `bryanwi09` user no longer exists after the reimage.
- [x] Verified from littlecreek: ai-nuc Ollama `:11434` returns 200 and `https://buzz.bryanwills.dev/health` returns 200.
- [x] Fixed Argo CD: `argocd-applicationset-controller` had crash-looped 11,513 times over 57 days because the `applicationsets.argoproj.io` CRD was never installed (too large for client-side apply). Installed it with server-side apply for the running version:

```bash
k3s kubectl apply --server-side --force-conflicts \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.5.3/manifests/crds/applicationset-crd.yaml
k3s kubectl -n argocd rollout restart deploy/argocd-applicationset-controller
```

- [ ] Optional: allow Mac to littlecreek in the tailnet SSH policy and close public `:22` (root login over the public IP is the current path).
- [ ] Optional: copy kubeconfig to the Mac (`sudo k3s kubectl config view --raw`, replace `127.0.0.1` with the reachable address).

**Verify:** `ssh little-creek k3s kubectl -n argocd get pods` shows every pod `1/1 Running`.

---

## Phase 2: agent image (GitHub Actions + GHCR)

**Owner:** Bryan (merge + Actions); agents may draft manifests only.

- [x] Merge `office-plan` changes for `images/buzz-agent-runner/` and `.github/workflows/buzz-agent-runner.yml`.
- [x] Run workflow (push to `main` or `workflow_dispatch` with `buzz_ref=main`).
- [ ] Make `ghcr.io/bryanwills/buzz-agent-runner` public, or create `imagePullSecret` on littlecreek.

**Verify:** `docker pull ghcr.io/bryanwills/buzz-agent-runner:latest` succeeds from a machine that will pull on behalf of the cluster.

- [ ] Pin `gitops/buzz-agents/*` image tag to `sha-<short>` from CI output.

**Verify:** Image digest in manifest matches GHCR.

---

## Phase 3: agent identities

**Owner:** Bryan

- [x] Generate Nostr keypairs per agent (`buzz-cli` / `buzz-admin generate-key`, or Buzz desktop).
- [ ] Register each pubkey as relay member (desktop or `buzz-admin add-member` with relay signing key on netcup).
- [x] Create Kubernetes Secret (committed to gitops/buzz-agents/secret.yaml, included in kustomization):

```bash
kubectl -n buzz-agents create secret generic buzz-agent-keys \
  --from-literal=chief-of-staff='nsec1...' \
  --from-literal=worker-0='nsec1...' \
  --from-literal=worker-1='nsec1...'
```

**Verify:** `kubectl -n buzz-agents get secret buzz-agent-keys` exists; agents appear in Buzz desktop member list.

---

## Phase 4: Argo CD bootstrap

**Owner:** Bryan

- [ ] Apply app-of-apps:

```bash
sudo k3s kubectl apply -n argocd -f https://raw.githubusercontent.com/bryanwills/office-plan/main/gitops/argocd/root-app.yaml
```

- [ ] Sync Application `root`, then `buzz-agents` (manual sync while automated policy is off).
- [ ] When pods run cleanly, enable automated sync on `gitops/argocd/apps/buzz-agents.yaml` (`prune` + `selfHeal`).

**Verify:** `kubectl -n buzz-agents get pods`; chief and `worker-0`, `worker-1` `Running`; Argo shows Healthy/Synced.

---

## Phase 5: personas and first test project

**Owner:** Bryan + chief agent

- [ ] Confirm personas mounted from `gitops/buzz-agents/personas/` via ConfigMap.
- [ ] Post a small idea in `#projects`; chief drafts plan; Bryan approves with reaction/reply.
- [ ] Workers claim one task, branch in `/workspace`, post summary/diff for review.

**Verify:** No merges to `main`; thread shows approval before worker messages.

---

## Phase 6: Nexus iOS integration

**Owner:** Bryan (later)

- [ ] Small MCP server on Tailscale wrapping `buzz-cli`: `start_project`, `project_status`, `list_overnight_results`.
- [ ] Add in Nexus Settings → Plugins.

**Verify:** Plugin calls succeed against relay from phone on Tailscale.

---

## Phase 7: overnight reliability

**Owner:** Bryan

- [ ] Fail-safe when ai-nuc is away: agents post blocked status (persona + `BUZZ_AGENT_LLM_TIMEOUT_SECS`).
- [ ] ntfy via existing netcup ntfy stack on hard failures (TODO: wire alert on pod crash loop).
- [ ] Document GPU contention (Nexus chat, Kokoro CPU on `:8880`, agent bursts).

**Verify:** Stop Ollama on ai-nuc; agents post status within timeout, no tight retry storm.

---

## k3s to AKS mapping

| littlecreek k3s | Azure AKS rehearsal |
|-----------------|----------------------|
| Argo CD in `argocd` | Argo CD or Flux GitOps extension |
| `kubectl create secret` / SealedSecrets (future) | Azure Key Vault + Secrets Store CSI |
| `NetworkPolicy` | Azure CNI + Cilium/Calico policies |
| GHCR image | Azure Container Registry |
| Tailscale to ai-nuc / netcup | VNet, private endpoints, VPN/ExpressRoute |
| k3s `local-path` (if used) | Azure Disk CSI |
| netcup Traefik TLS front door | Application Gateway or AGIC ingress |

---

## Risks

| Risk | Mitigation |
|------|------------|
| 27B tool-calling still flakes | Small tasks, `BUZZ_AGENT_MAX_ROUNDS_*`, measure before overnight trust |
| ai-nuc mobility | Pause + channel status; do not infinite retry |
| Wide egress for git | NetworkPolicy allows 443/22 globally (documented tradeoff); tighten later |
| GHCR private image | Public package or `imagePullSecret` before sync |
| `BUZZ_API_TOKEN` | TODO: set if relay enforces token auth beyond NIP-98 |

---

## Rollback

1. Argo: disable automated sync on `buzz-agents`, delete Application or scale Deployments/StatefulSet to zero.
2. `kubectl -n buzz-agents delete statefulset worker deployment chief-of-staff`.
3. Leave relay and netcup Compose untouched (stateful data).
4. Revert image pin in git if a bad image shipped; older `sha-*` tag remains in GHCR history.