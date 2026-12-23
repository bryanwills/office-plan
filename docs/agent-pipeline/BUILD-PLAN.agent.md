# AGENT PLAN: Nexus idea-to-agents pipeline (OpenCode build spec, lean)

Human version: BUILD-PLAN.md (full commands per phase, verification, rationale). Sources: SOURCES.md.
Files to copy: docs/agent-pipeline/reference/** (full contents, tested where noted). Templates: docs/agent-pipeline/templates/{AGENTS,SOUL,DESIGN}.md.

## RULES (non-negotiable)
- One phase per branch `claude/agent-pipeline-pN-<topic>` off origin/main; one draft PR; STOP after each phase for Bryan's review. Never commit/push/merge main. Never force-push.
- No secrets in git (nsec, tokens, .pem, .env, kubeconfig). Secrets are hand-made on hosts. Never `--no-verify`.
- Commands that change ai-nuc, littlecreek or netcup: print them for Bryan to run; do not run them yourself unless Bryan says so. Read-only checks are fine.
- Verify claims at the source; if a command/flag differs from this plan, check `--help`/docs, fix, and note it in the PR.
- No em/en dashes in any file or message. Results-only reporting.
- N+1 for any capacity choice.

## FACTS (verified 2026-12-22/23)
- Repo github.com/bryanwills/office-plan (public; history rewritten 2026-12-22, fresh clone needed). Argo CD on littlecreek syncs main: gitops/argocd/root-app.yaml -> gitops/argocd/apps/*.
- Relay wss://buzz.bryanwills.dev on netcup; compose /opt/stacks/buzz/deploy/compose; ALWAYS ./netcup.sh (never run.sh). buzz-admin inside relay: `./netcup.sh exec -T relay /usr/local/bin/buzz-admin <generate-key|add-member --pubkey X|list-members>`.
- k3s "littlecreek" via `ssh little-creek` (root). ns buzz-agents: deploy chief-of-staff, sts worker (worker-0/1), container "harness", image ghcr.io/bryanwills/buzz-agent-runner:sha-513c849 (bump all refs together after CI). Secret buzz-agent-keys hand-made. #projects id 680f4894-9496-4930-bfc8-1c940882ad24.
- ai-nuc 100.73.71.29: Ollama :11434 (/v1 OpenAI-compatible), 3090 Ti 24 GB; SearXNG :8888 (`/search?format=json&q=`). Models qwen3.8:27b (heavy), qwen3.5:9b (light). Agents need >=64k ctx; 24 GB defaults to 32k -> create qwen3.8:27b-64k.
- buzz-cli: `buzz messages get --channel C --since TS --format agent` -> [{id,pubkey,kind,created_at,content,tags}]; `buzz messages send --channel C --content - [--reply-to ID]` (stdin); env BUZZ_PRIVATE_KEY, BUZZ_RELAY_URL. `buzz users get` = own profile. buzz-acp/buzz-agent no longer in block/buzz; agents draft-create removed.
- Existing agent.py: chat only. NetworkPolicy buzz-agents already allows 443/22 egress to public IPs.
- OpenCode 2: config `providers.ollama.settings.baseURL` (incl /v1), `permissions` = ordered [{action,resource,effect}], last match wins, unmatched=ask; actions shell/edit/read/webfetch/skill/subagent/external_directory. `opencode run --auto --archived --model ollama/<m> --format json "<prompt>"`. Skills read from ~/.config/opencode/skills, ~/.agents/skills, ~/.claude/skills, .opencode/skills, .agents/skills. AGENTS.md: ~/.config/opencode/AGENTS.md + workspace upward; `instructions` adds files. Agents: ~/.config/opencode/agents/*.md, `mode: subagent`. V2 reads V1 config.
- GitHub App installation tokens: POST /app/installations/{id}/access_tokens with {repositories:[names], permissions:{...}}, 1 h expiry.
- Nexus Jobs MVP (project files nexus-jobs/) = origin of worker.sh (nexus-job.sh) and Ollama override.

## DECISIONS
D1 OpenCode in K8s Jobs driven by new chief.py (not buzz-acp, not Goose). D2 Jobs in ns agent-jobs; chief SA has Role there only (jobs, jobs/status, pods get/list, pods/log get, secrets create). D3 workers hold no Nostr key; chief is only Buzz voice. D4 max_concurrent_jobs 2, quota pods 3. D5 GitHub App `bryanwills-agents`, per-Job 1 h token scoped to one repo, per-Job Secret ownerRef'd to Job. D6 hardened pod per Job now; per-repo devcontainer images via devcontainers/ci later (no DinD/kaniko). D7 schedule in chief ConfigMap schedule.yaml. D8 research gate: >=50 sources, >=2 passes, >=2 calendar days. D9 research/plans for repo-less ideas -> private bryanwills/idea-forge. D10 skills via private bryanwills/agent-skills cloned by init container to ~/.agents.

## PHASES (copy -> verify -> PR -> STOP)
P0 secret scan + prep. Copy reference/.gitleaks.toml -> /.gitleaks.toml, reference/.pre-commit-config.yaml -> /, reference/.github/workflows/secret-scan.yml -> .github/workflows/, templates/AGENTS.md -> /AGENTS.md (set test cmd `mkdocs build --strict`), /CLAUDE.md = "See AGENTS.md.". Fix implementation_plan.md Phase 3 line claiming keys were committed to secret.yaml. Print for Bryan: scripts/agents-inventory.sh (Mac + `ssh ai-nuc 'bash -s' <`), scripts/ai-nuc-ollama-64k.sh, Ollama override lines (FLASH_ATTENTION=1, KV_CACHE_TYPE=q8_0, NUM_PARALLEL=1, MAX_LOADED_MODELS=2, MAX_QUEUE=64, KEEP_ALIVE=10m; merge, keep existing). VERIFY: `gitleaks git --config .gitleaks.toml --redact` no leaks; secret-scan green; ollama ps 100% GPU ctx 65536.
P1 rules + skills. Global copies to ~/.config/opencode only if missing; add instructions [SOUL, DESIGN] to existing config after backup. Bryan creates private repos agent-skills, idea-forge, agent-sandbox (`gh repo create ... --private --add-readme`). Run scripts/sync-agent-skills.sh (rsync ~/.agents -> clone, deref symlinks, gitleaks, draft PR). VERIFY: skills listed via gh api contents; `@` in OpenCode shows them.
P2 GitHub App (Bryan, browser): Contents RW, Pull requests RW, Checks R, webhook off, this account only; install on agent-skills, idea-forge, agent-sandbox; key -> `kubectl -n buzz-agents create secret generic github-app --from-file=private-key.pem=...` then shred; IDs via `gh api user/installations`. Rulesets protect-main (needs Pro on private repos). VERIFY: secret exists; no .pem left in Downloads.
P3 worker image. Copy reference/images/agent-worker -> images/agent-worker; reference/.github/workflows/agent-worker.yml -> .github/workflows/. Pin OPENCODE_VERSION=`npm view opencode-ai version` (replace CHANGE_ME_PIN_IN_PHASE_3), GITLEAKS_VERSION=latest tag. If OpenCode major is 1, convert opencode.jsonc to V1. If `opencode run` needs a server in a bare container, add `--standalone` in worker.sh. Test build+run on ai-nuc (docker, --network host, AGENT_NO_PUSH=1, REPO_URL public). VERIFY: last log line `AGENT_RESULT {"status":"ok"...`; CI green incl. fake-nsec smoke; package public.
P4 ns agent-jobs. Copy reference/gitops/agent-jobs/*.yaml -> gitops/agent-jobs/ (smoke-job.example.yaml, np-test.example.yaml stay out of kustomization), reference/gitops/argocd/apps/agent-jobs.yaml -> gitops/argocd/apps/. VERIFY: can-i create jobs/secrets yes, get secrets no, pods/exec no, jobs in buzz-agents no; smoke Job AGENT_RESULT ok; np-test: relay 000, github 200, ollama 200, k8s-api 000.
P5a chief code. Copy reference/images/buzz-agent-runner/{chief.py,test_chief.py,requirements.txt,Dockerfile,entrypoint.sh} -> images/buzz-agent-runner/. VERIFY: test_chief.py prints ALL OK (venv with pyyaml pyjwt; kubernetes is stubbed); CI builds runner.
P5b chief deploy. Copy reference/gitops/buzz-agents/*.yaml -> gitops/buzz-agents/ (adds serviceaccount-chief, pvc-chief, configmap-chief, networkpolicy-chief-api; updates deployment + kustomization). Fill configmap FILL_* from commands in BUILD-PLAN.md P5 (owner hex from list-members admin row, app_id, installation id, worker tag); bump all buzz-agent-runner refs to new sha; BRIDGE_PUBKEY_HEX empty for now. `grep -rn FILL gitops/` must be empty. VERIFY: chief log "watching channel"; e2e in #projects: idea -> P0001 received -> skip research -> plan Job -> plan ready -> approve -> build Jobs -> draft PRs in agent-sandbox -> done; pause/status/resume/stop all/resume work.
P6 bridge. Print for Bryan: scripts/netcup-bridge-setup.sh (RUNNER_TAG, CHIEF_PUBKEY_HEX), scp services/nexus-bridge/*, `docker compose up -d --build`, `buzz channels join` or add in app. PR: BRIDGE_PUBKEY_HEX into configmap-chief. Client config: MCP http://<netcup ts ip>:8097/mcp + Bearer; REST POST /api/ideas, GET /api/results. VERIFY: 401 without token, results with token, public IP closed.
P7 controls drill: quiet hours (no Job 23:05; `overnight on` starts one), 07:30 digest only, kill switch layers (Buzz stop all; Argo automated null + scale 0 + delete jobs; stop ollama; suspend App).
P8 devcontainers: per-repo devcontainers/ci@v0.3 image; chief schedule.yaml devcontainer_images map; init container copies toolbox (opencode binary, gitleaks, worker.sh, /etc/opencode, /etc/git-hooks, /etc/gitleaks) into emptyDir /opt/agent; image must be non-root + read-only-root compatible. VERIFY: Flutter repo Job runs `flutter test`, opens draft PR.
P9 retire sts worker + service-worker from kustomization (keep keys); update chief persona with commands; ntfy alert on chief restarts; yearly App key rotation; measure before raising concurrency.

## CHIEF COMMANDS (owner pubkey only, except idea/status also from bridge)
idea: <text> [title:] [repo:] | status [Pn] | approve Pn | revise Pn <notes> | repo Pn owner/name | reject Pn | retry Pn | skip research Pn | pause | resume | stop all | overnight on|off

## STATES
new -> researching -> research_waiting (repeat daily until gate) -> research_ready -> planning -> awaiting_approval -> approved -> (build per task, sequential) -> done; any failure -> blocked (retry returns to failed step).

## OPEN QUESTIONS (ask Bryan, do not guess)
1 quiet hours on before the rig moves to the bedroom? 2 GitHub Pro (private rulesets)? 3 first real repo after agent-sandbox?
