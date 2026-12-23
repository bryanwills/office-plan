# Build plan: Nexus idea-to-agents pipeline on local AI

**Status:** plan only, 2026-12-23. Nothing here is deployed. Branch `claude/agent-pipeline-build-plan`.
**For:** OpenCode on the MacBook Pro builds this, one phase at a time, with Bryan approving each PR.
**Agent version:** [BUILD-PLAN.agent.md](BUILD-PLAN.agent.md). **Kickoff prompt:** [KICKOFF-PROMPT.md](KICKOFF-PROMPT.md).
**Sources:** [SOURCES.md](SOURCES.md) (numbers in brackets below, like [6], point there).

## 1. What you get at the end

You tell Nexus an idea (voice or text). Nexus hands it to the chief of staff in `#projects`. The chief
researches it for at least two days and 50 sources, writes a plan, and asks you to approve it in Buzz.
After you reply `approve P0007`, it spins up worker agents that build each task in an isolated
workspace on your 3090 Ti models, test it, and open draft PRs. You only hear about results, decisions
and breakages. Heavy GPU work respects quiet hours you set. One message stops everything.

```
Nexus (iPhone, Mac)          OpenCode on the Mac (also an MCP client)
   |  MCP or REST, Tailscale only, bearer token
   v
nexus-bridge (netcup, Docker)  --buzz-cli-->  #projects on wss://buzz.bryanwills.dev
                                                   ^
                                                   | reads ideas, posts results (only Buzz voice)
littlecreek k3s, namespace buzz-agents             |
  chief-of-staff (chief.py): queue, state, schedule, approvals, GitHub App token minting
        | creates Jobs (narrow RBAC)
        v
littlecreek k3s, namespace agent-jobs (locked down, max 2 running, quota 3)
  Job: research | plan | build   image ghcr.io/bryanwills/agent-worker
    init: clone private skills repo -> ~/.agents/skills
    worker.sh -> OpenCode 2 (subagents: researcher, reviewer, tester) -> branch claude/... -> draft PR
        | Tailscale
        v
ai-nuc: Ollama qwen3.8:27b-64k (heavy), qwen3.5:9b (light), SearXNG :8888
```

## 2. What exists today (checked 2026-12-22 and 23)

- **Agents only chat.** `images/buzz-agent-runner/agent.py` polls `#projects`, sends mentions to Ollama,
  posts the reply. No tools, no git, no spawning. It reads a `sender` field that buzz-cli does not
  return (the field is `pubkey`) [1], harmless today because it is only logged.
- **Egress is already open for GitHub.** `gitops/buzz-agents/networkpolicy.yaml` allows TCP 443 and 22 to
  any public address. The gap is credentials and tooling, not network.
- **buzz-acp is gone from block/buzz.** The workspace no longer has `buzz-acp` or `buzz-agent` crates, the
  Kubernetes provider binding was removed, and the desktop app runs agents only while it is open [1][2][4].
  So the plan does not depend on Buzz's own harness. Buzz stays the chat, approval and audit channel.
- **You already built most of a worker.** The Nexus Jobs MVP (project files `nexus-jobs/`) has a job image
  with OpenCode, git and gh, a `nexus-job.sh` that clones, branches, plans, builds and opens a draft PR, and
  an Ollama override for 64k context. This plan reuses it inside Kubernetes Jobs instead of `docker run`.
- **Secret scanning is not in office-plan yet.** No `.gitleaks.toml`, no pre-commit config, no CI scan on
  main. The rotation guide on `claude/nostr-key-rotation` has the tested Nostr rule; Phase 0 lands it.
- **Stale line to fix:** `implementation_plan.md` Phase 3 still says the keys were "committed to
  gitops/buzz-agents/secret.yaml". Phase 0 corrects it so no agent copies that pattern.

## 3. Decisions (and why)

| # | Decision | Why | Trade-off accepted |
|---|---|---|---|
| D1 | **Harness: OpenCode 2 inside Kubernetes Jobs**, run by a new `chief.py`, not buzz-acp or Goose | You use OpenCode on the Mac already; it reads `~/.agents/skills` and `AGENTS.md` natively [5][10]; it has subagents [8] and a headless `run --auto` mode [9]; your Nexus Jobs worker already uses it. buzz-acp is no longer shipped as a server harness [1][4]. Goose would work but adds a second tool and skills path. | We own a small orchestrator (about 500 lines) instead of using a ready harness. |
| D2 | **The chief spawns Jobs in a separate namespace `agent-jobs`** with a Role that can create Jobs and Secrets there and nothing else | Least privilege: the chief cannot read any Secret, cannot touch `buzz-agents`, cannot exec. Workers get no Kubernetes API token at all. | Cross-namespace RBAC is slightly more YAML. |
| D3 | **Workers hold no Nostr key.** The chief is the only Buzz voice and posts on their behalf | No key pool or per-job key registration on netcup (that would need the cluster to reach `buzz-admin` inside the relay container). A leaked worker cannot impersonate anyone in Buzz. | You see one agent posting in Buzz, with the worker named in each message, not separate worker accounts. The two StatefulSet worker keys are retired in Phase 9 (kept, not deleted). |
| D4 | **Spawning cap: 2 concurrent Jobs, quota 3 pods (N+1)**, more via subagents inside a Job | One 3090 Ti serves one 27B request at a time (`OLLAMA_NUM_PARALLEL=1` [15]); a second Job usually runs tests or installs while the first is thinking. Subagents are free (same pod, same model queue). | Raise `max_concurrent_jobs` only after measuring GPU queue time. |
| D5 | **GitHub App with 1-hour tokens per Job**, scoped to the one repo the Job works on [21] | A fine-grained PAT would author PRs as you, and you cannot approve your own PR, so branch protection could not require your review. App tokens expire in an hour and are minted per Job, so a leak is small and short. | You create the App once in the browser (Phase 2). |
| D6 | **Isolation now: one hardened pod per Job** (non-root, read-only root FS, no caps, no SA token, restricted Pod Security, egress policy). **Devcontainers later:** per-repo devcontainer images prebuilt in CI [20], with the OpenCode toolbox injected by an init container (Phase 8) | Docker-in-Docker and Kaniko (envbuilder [19]) need root and destructive filesystem work inside the cluster. Prebuilding in CI keeps pods unprivileged. | Repos without a devcontainer use the generic worker image (Node 22, Python, build tools). Flutter or Rust repos need Phase 8 first. |
| D7 | **Schedule lives in the chief** (ConfigMap `schedule.yaml`), not CronJobs [18] | The chief already holds the queue; one place to read and change. Toggle from Buzz: `overnight on`, `pause`, `resume`, `stop all`. | The chief must be running for the schedule to work (it is a Deployment, Argo self-heals it). |
| D8 | **Research is a Job kind with a hard rule in code**: at least 50 sources, at least 2 passes, on at least 2 calendar days before planning | Matches your standing research rule and stops "done same day". Search goes through your SearXNG on ai-nuc, so queries are aggregated on your box. | A new idea takes at least until the next day to reach a plan. `skip research P0007` exists for small fixes and pipeline tests only. |
| D9 | **Research and plans for ideas without a repo go to a new private repo `bryanwills/idea-forge`**, never to public office-plan | office-plan is public. Publishing an invention idea (like the wearable signing key) can count as prior disclosure. | One more private repo. |
| D10 | **Skills reach workers through a private repo `bryanwills/agent-skills`** synced from `~/.agents`, cloned read-only into each Job | The worker image is public, so private or licensed skills must never be baked into it. OpenCode reads `~/.agents/skills` automatically [5]. | You run one sync script when you add skills (Phase 1). |

## 4. How you steer it (Buzz `#projects`, from your own Buzz identity)

| You type | What happens |
|---|---|
| `idea: <text>` (optional lines `title: ...`, `repo: owner/name`) | New project `P000N`, research starts at the next allowed window |
| `status` or `status P0007` | One-line status per open project, plus pause or overnight mode |
| `approve P0007` | Starts building the approved plan (needs a repo) |
| `revise P0007 <notes>` | Replans with your notes |
| `repo P0007 bryanwills/name` | Sets the repo (you create repos; agents never do) |
| `reject P0007 <why>` | Closes it |
| `retry P0007` | Re-runs the step that failed |
| `skip research P0007` | Small fixes and tests only |
| `pause` / `resume` | No new Jobs / continue |
| `stop all` | Kill switch: deletes every agent Job and pauses the queue |
| `overnight on` / `overnight off` | Lets heavy GPU Jobs start during tonight's quiet hours |

Only your pubkey can steer. The Nexus bridge can submit ideas and ask for status, never approve.

## 5. Where things run

| Host | How you reach it | Runs |
|---|---|---|
| MacBook Pro | local | OpenCode (builds this plan), git, gh, browser for the GitHub App |
| ai-nuc | `ssh ai-nuc` (Tailscale) | Ollama on the 3090 Ti, SearXNG, a second `~/.agents` |
| littlecreek | `ssh little-creek` (public IP, root) | k3s, Argo CD, chief, agent Jobs |
| netcup | `ssh netcup` | Buzz relay (`/opt/stacks/buzz/deploy/compose`, always `./netcup.sh`), nexus-bridge |

If an alias does not resolve, use the Tailscale name, for example `ssh bryanwills@netcup-gateway.taild5c0d3.ts.net`.

## 6. Phases

Rules for every phase: one branch per phase named `claude/agent-pipeline-pN-<topic>`, one draft PR, you
merge. Argo CD only syncs `main`, so nothing deploys until you merge. Merge this plan PR first (docs only)
so later branches can copy from `docs/agent-pipeline/reference/`.

The office-plan history was rewritten on 2026-12-22. Every machine needs a fresh clone (Phase 0 does it).

### Phase 0: Prep, inventory and secret scanning

**Mac**

```bash
opencode --version                       # expect 2.x; if 1.x, see the note in reference/images/agent-worker/opencode/opencode.jsonc
gh auth status
command -v gitleaks || brew install gitleaks
mkdir -p ~/.config/gitleaks ~/code
cd ~/code
[ -d office-plan ] && mv office-plan "office-plan.pre-rewrite-$(date +%Y%m%d)"
gh repo clone bryanwills/office-plan && cd office-plan
cp docs/agent-pipeline/reference/.gitleaks.toml ~/.config/gitleaks/gitleaks.toml
bash docs/agent-pipeline/reference/scripts/agents-inventory.sh | tee /tmp/agents-mac.txt
ssh ai-nuc 'bash -s' < docs/agent-pipeline/reference/scripts/agents-inventory.sh | tee /tmp/agents-ai-nuc.txt
ssh little-creek 'kubectl get nodes -o wide; kubectl get sc; kubectl describe node littlecreek | sed -n "/Allocatable/,/Events/p"; kubectl -n buzz-agents get pods'
```

**ai-nuc (Ollama context for agents).** Agents need at least 64k context; a 24 GB card defaults to 32k [14].

```bash
ssh ai-nuc 'bash -s' < docs/agent-pipeline/reference/scripts/ai-nuc-ollama-64k.sh
ssh ai-nuc 'systemctl cat ollama | grep -E "^Environment="'
```

If these lines are missing from the Ollama override, add them with `ssh -t ai-nuc sudo systemctl edit ollama`
(keep anything already there, including the keepalive work on `claude/ollama-keepalive-warmup`), then
`ssh ai-nuc sudo systemctl restart ollama`:

```ini
[Service]
Environment="OLLAMA_FLASH_ATTENTION=1"
Environment="OLLAMA_KV_CACHE_TYPE=q8_0"
Environment="OLLAMA_NUM_PARALLEL=1"
Environment="OLLAMA_MAX_LOADED_MODELS=2"
Environment="OLLAMA_MAX_QUEUE=64"
Environment="OLLAMA_KEEP_ALIVE=10m"
```

Also copy the gitleaks config to ai-nuc: `scp docs/agent-pipeline/reference/.gitleaks.toml ai-nuc:.config/gitleaks/gitleaks.toml` (run `ssh ai-nuc mkdir -p .config/gitleaks` first).

**Repo PR `claude/agent-pipeline-p0-secret-scan`** (Mac, in `~/code/office-plan`):

```bash
git checkout -b claude/agent-pipeline-p0-secret-scan origin/main
cp docs/agent-pipeline/reference/.gitleaks.toml .gitleaks.toml
cp docs/agent-pipeline/reference/.pre-commit-config.yaml .pre-commit-config.yaml
mkdir -p .github/workflows && cp docs/agent-pipeline/reference/.github/workflows/secret-scan.yml .github/workflows/
cp docs/agent-pipeline/templates/AGENTS.md AGENTS.md
printf 'See AGENTS.md.\n' > CLAUDE.md
```

Then edit two things by hand in that branch: in `AGENTS.md` set the test command line to
`Test command: mkdocs build --strict`, and in `docs/infrastructure/stacks/buzz/implementation_plan.md`
replace "committed to gitops/buzz-agents/secret.yaml, included in kustomization" with "created by hand
on littlecreek, never in git (see gitops/buzz-agents/secret.example.yaml)". Install the hook and push:

```bash
pre-commit install && pre-commit run --all-files
git add -A && git commit -m "chore: gitleaks with Nostr rule, pre-commit, CI secret scan, AGENTS.md"
git push -u origin claude/agent-pipeline-p0-secret-scan
gh pr create --draft --fill
```

**Verify:** `secret-scan` check is green on the PR. `gitleaks git --config .gitleaks.toml --redact` prints `no leaks found`.
`ollama ps` on ai-nuc shows `qwen3.8:27b-64k` at `100% GPU` with context 65536. You have both inventory files.

### Phase 1: Shared rules and skills

**Global rules on the Mac** (only adds files that are missing; never overwrites yours):

```bash
mkdir -p ~/.config/opencode
for f in AGENTS SOUL DESIGN; do
  if [ -e ~/.config/opencode/$f.md ]; then echo "kept your ~/.config/opencode/$f.md"; else cp docs/agent-pipeline/templates/$f.md ~/.config/opencode/; fi
done
ls ~/.config/opencode/
```

Then add SOUL.md and DESIGN.md to the `instructions` list in your existing `~/.config/opencode/opencode.json`
or `.jsonc` (OpenCode loads `~/.config/opencode/AGENTS.md` by itself [10]). Back the file up first:
`cp ~/.config/opencode/opencode.json* /tmp/`. The entry is:
`"instructions": ["~/.config/opencode/SOUL.md", "~/.config/opencode/DESIGN.md"]`. Do the same on ai-nuc if you run OpenCode there.

**Two private repos** (you run these; creating repos is your call):

```bash
gh repo create bryanwills/agent-skills --private --add-readme --description "Shared agent skills, copy of ~/.agents"
gh repo create bryanwills/idea-forge --private --add-readme --description "Agent research and plans"
gh repo create bryanwills/agent-sandbox --private --add-readme --description "Throwaway repo for agent pipeline tests"
```

**Sync skills** (Mac first, then ai-nuc only if its inventory showed skills the Mac lacks):

```bash
bash docs/agent-pipeline/reference/scripts/sync-agent-skills.sh
```

Review and merge the draft PR it opens in `bryanwills/agent-skills`. For ai-nuc:
`scp docs/agent-pipeline/reference/scripts/sync-agent-skills.sh ai-nuc:/tmp/ && ssh ai-nuc bash /tmp/sync-agent-skills.sh`.

**Verify:** `gh api repos/bryanwills/agent-skills/contents --jq '.[].name'` lists your skills folders.
In OpenCode on the Mac, type `@` and confirm your skills appear. Ask OpenCode "which skills do you have
for UI design?" and it should name them.

### Phase 2: GitHub App (browser, about 10 minutes)

1. Open https://github.com/settings/apps/new
2. Name `bryanwills-agents` (if taken, pick another and use it everywhere this plan says `bryanwills-agents`).
   Homepage `https://github.com/bryanwills`. Uncheck **Webhook > Active**.
3. Repository permissions: **Contents** Read and write, **Pull requests** Read and write, **Checks** Read-only
   (Metadata becomes Read-only by itself). No account permissions. **Only on this account.** Create.
4. On the app page, **Generate a private key**. A `.pem` downloads.
5. **Install App** > Only select repositories: `idea-forge`, `agent-skills`, `agent-sandbox`. Add app repos later
   (MealForge and others) the same way.

Then on the Mac:

```bash
gh api user/installations --jq '.installations[] | select(.app_slug=="bryanwills-agents") | {app_id, id}'
PEM="$(ls -t ~/Downloads/bryanwills-agents.*.private-key.pem | head -1)"
scp "$PEM" little-creek:/root/github-app.pem
ssh little-creek 'kubectl -n buzz-agents create secret generic github-app --from-file=private-key.pem=/root/github-app.pem && shred -u /root/github-app.pem'
mkdir -p ~/.keys && chmod 700 ~/.keys && mv "$PEM" ~/.keys/ && chmod 600 ~/.keys/*.pem
```

Write down `app_id` and `id` (installation ID) from the first command; Phase 5 uses them.

**Protect main on each repo** (works on public repos on any plan; private repos need GitHub Pro or Team,
and the call fails with 403 otherwise; the worker hooks and token scopes still block main without it):

```bash
for r in agent-sandbox idea-forge agent-skills; do
gh api -X POST "repos/bryanwills/$r/rulesets" --input - <<'JSON'
{"name":"protect-main","target":"branch","enforcement":"active",
 "conditions":{"ref_name":{"include":["~DEFAULT_BRANCH"],"exclude":[]}},
 "rules":[{"type":"deletion"},{"type":"non_fast_forward"},
  {"type":"pull_request","parameters":{"required_approving_review_count":1,"dismiss_stale_reviews_on_push":true,
   "require_code_owner_review":false,"require_last_push_approval":true,"required_review_thread_resolution":false}}],
 "bypass_actors":[]}
JSON
done
```

**Verify:** `ssh little-creek 'kubectl -n buzz-agents get secret github-app -o jsonpath="{.data}" | head -c 40; echo'`
shows a `private-key.pem` key (base64, do not paste it anywhere). `ls ~/Downloads/*private-key.pem` finds nothing.

### Phase 3: Worker image

Branch `claude/agent-pipeline-p3-worker-image` (Mac):

```bash
git checkout -b claude/agent-pipeline-p3-worker-image origin/main
mkdir -p images .github/workflows
cp -R docs/agent-pipeline/reference/images/agent-worker images/agent-worker
cp docs/agent-pipeline/reference/.github/workflows/agent-worker.yml .github/workflows/
V="$(npm view opencode-ai version)"; echo "OpenCode $V"
sed -i '' "s/CHANGE_ME_PIN_IN_PHASE_3/$V/" images/agent-worker/Dockerfile
G="$(gh api repos/gitleaks/gitleaks/releases/latest --jq .tag_name | sed 's/^v//')"; echo "gitleaks $G"
sed -i '' "s/^ARG GITLEAKS_VERSION=.*/ARG GITLEAKS_VERSION=$G/" images/agent-worker/Dockerfile
```

If `$V` starts with `1.`, convert `images/agent-worker/opencode/opencode.jsonc` to the V1 shape [11]
before going on. If the test run below fails because `opencode run` wants a running server, add
`--standalone` to the `opencode run` line in `worker.sh` (it starts a private server [9]). Build and test on ai-nuc (it has Docker and reaches Ollama locally):

```bash
cp docs/agent-pipeline/templates/{AGENTS,SOUL,DESIGN}.md images/agent-worker/
rsync -a --delete images/agent-worker/ ai-nuc:/tmp/agent-worker/
rm images/agent-worker/{AGENTS,SOUL,DESIGN}.md          # CI copies them; keep one source of truth
ssh ai-nuc 'cd /tmp/agent-worker && docker build -t agent-worker:test . \
  && docker run --rm --entrypoint opencode agent-worker:test --version \
  && docker run --rm --network host -e KIND=plan -e PROJECT_ID=P0000 -e TITLE=smoke \
     -e PROMPT_B64=QWRkIGEgb25lLWxpbmUgImhlbGxvIGZyb20gYWdlbnRzIiBub3RlIHRvIFJFQURNRS5tZC4= \
     -e REPO=bryanwills/office-plan -e REPO_URL=https://github.com/bryanwills/office-plan.git \
     -e BRANCH=claude/smoke-test -e WORK_DIR_IN_REPO=plans/p0000-smoke -e MODEL=qwen3.8:27b-64k \
     -e MODEL_BASE_URL=http://127.0.0.1:11434/v1 -e MODEL_API_KEY=ollama -e AGENT_NO_PUSH=1 \
     agent-worker:test | tail -3'
```

Commit, push, open a draft PR. After you merge, the workflow publishes
`ghcr.io/bryanwills/agent-worker:sha-<7>`. Make the package public once (no secrets are in it):
https://github.com/users/bryanwills/packages/container/agent-worker/settings > Change visibility > Public.

**Verify:** the last line of the ai-nuc run starts with `AGENT_RESULT {"status":"ok"`. The `agent-worker`
workflow is green, including its smoke step that proves gitleaks catches a fake nsec.
`docker pull ghcr.io/bryanwills/agent-worker:sha-<7>` works without logging in.

### Phase 4: Locked-down namespace for agent Jobs

Branch `claude/agent-pipeline-p4-agent-jobs`:

```bash
git checkout -b claude/agent-pipeline-p4-agent-jobs origin/main
mkdir -p gitops/agent-jobs
cp docs/agent-pipeline/reference/gitops/agent-jobs/*.yaml gitops/agent-jobs/      # the two *.example.yaml files are not in kustomization.yaml
cp docs/agent-pipeline/reference/gitops/argocd/apps/agent-jobs.yaml gitops/argocd/apps/
```

Commit, PR, merge. The root app picks up the new Application.

**Verify** (Mac):

```bash
ssh little-creek 'kubectl -n argocd get app agent-jobs; kubectl get ns agent-jobs --show-labels; kubectl -n agent-jobs get quota,limitrange,networkpolicy,sa
for v in "create jobs" "create secrets" "get secrets" "create pods/exec"; do echo "$v: $(kubectl auth can-i $v -n agent-jobs --as=system:serviceaccount:buzz-agents:chief-of-staff)"; done
echo "jobs in buzz-agents: $(kubectl auth can-i create jobs -n buzz-agents --as=system:serviceaccount:buzz-agents:chief-of-staff)"'
```

Expected: `create jobs: yes`, `create secrets: yes`, `get secrets: no`, `create pods/exec: no`, `jobs in buzz-agents: no`.

**Smoke Job** (no token, pushes nothing):

```bash
TAG="sha-$(gh run list --repo bryanwills/office-plan --workflow agent-worker.yml --branch main --status success --limit 1 --json headSha --jq '.[0].headSha[0:7]')"
sed "s/sha-FILL/$TAG/" gitops/agent-jobs/smoke-job.example.yaml | ssh little-creek 'kubectl apply -f -'
ssh little-creek 'kubectl -n agent-jobs wait --for=condition=complete job/smoke-plan --timeout=1800s; kubectl -n agent-jobs logs job/smoke-plan | tail -3; kubectl -n agent-jobs delete job smoke-plan'
```

**Network check** (the worker must not reach the relay or the cluster API):

```bash
ssh little-creek 'kubectl apply -f -' < gitops/agent-jobs/np-test.example.yaml
sleep 30; ssh little-creek 'kubectl -n agent-jobs logs np-test; kubectl -n agent-jobs delete pod np-test'
```

Expected: `relay: 000` (blocked), `github: 200`, `ollama: 200`, `k8s-api: 000` (blocked).

### Phase 5: The chief becomes an orchestrator

Two PRs, because the runner image must be built before the cluster can use it (the same flow as PR #2 and #3).

**PR 5a `claude/agent-pipeline-p5a-chief-code`** (image only; the cluster keeps the old tag, nothing changes yet):

```bash
git checkout -b claude/agent-pipeline-p5a-chief-code origin/main
cp docs/agent-pipeline/reference/images/buzz-agent-runner/{chief.py,test_chief.py,requirements.txt,Dockerfile,entrypoint.sh} images/buzz-agent-runner/
python3 -m venv /tmp/chief-venv && /tmp/chief-venv/bin/pip -q install pyyaml pyjwt
(cd docs/agent-pipeline/reference/images/buzz-agent-runner && /tmp/chief-venv/bin/python test_chief.py)   # must print ALL OK
```

Commit, PR, merge, wait for the `buzz-agent-runner` workflow.

**Values for the ConfigMap** (Mac; each prints a value, nothing secret):

```bash
# Your Buzz pubkey: the row with role admin that is you (agents are role member)
ssh netcup 'cd /opt/stacks/buzz/deploy/compose && ./netcup.sh exec -T relay /usr/local/bin/buzz-admin list-members'
# Chief pubkey (needed in Phase 6)
ssh little-creek 'kubectl -n buzz-agents exec deploy/chief-of-staff -- buzz users get' | jq -r '.. | .pubkey? // empty' | head -1
# GitHub App IDs
gh api user/installations --jq '.installations[] | select(.app_slug=="bryanwills-agents") | "\(.app_id) \(.id)"'
# Image tags
echo "worker sha-$(gh run list --workflow agent-worker.yml --branch main --status success --limit 1 --json headSha --jq '.[0].headSha[0:7]')"
echo "runner sha-$(gh run list --workflow buzz-agent-runner.yml --branch main --status success --limit 1 --json headSha --jq '.[0].headSha[0:7]')"
```

**PR 5b `claude/agent-pipeline-p5b-chief-deploy`:**

```bash
git checkout -b claude/agent-pipeline-p5b-chief-deploy origin/main
cp docs/agent-pipeline/reference/gitops/buzz-agents/*.yaml gitops/buzz-agents/
OWNER=<from list-members>; APPID=<app_id>; INST=<id>; WTAG=<worker sha-...>; RTAG=<runner sha-...>
sed -i '' "s/FILL_OWNER_PUBKEY_HEX/$OWNER/; s/FILL_GITHUB_APP_ID/$APPID/; s/FILL_GITHUB_APP_INSTALLATION_ID/$INST/; s/FILL_BRIDGE_PUBKEY_HEX//; s/agent-worker:sha-FILL/agent-worker:$WTAG/" gitops/buzz-agents/configmap-chief.yaml
sed -i '' "s/buzz-agent-runner:sha-[0-9a-f]*/buzz-agent-runner:$RTAG/g" gitops/buzz-agents/deployment-chief-of-staff.yaml gitops/buzz-agents/statefulset-worker.yaml
grep -rn FILL gitops/ && echo "something is still unfilled" || echo "all filled"
```

(The five values come from the commands above; this is the one place you paste values, because they
only exist after Phases 2 and 5a.) Commit, PR, merge.

**Verify:**

```bash
ssh little-creek 'kubectl -n argocd annotate app buzz-agents argocd.argoproj.io/refresh=hard --overwrite; sleep 90
kubectl -n buzz-agents get pods,pvc; kubectl -n buzz-agents logs deploy/chief-of-staff --tail=5'
```

Logs show `chief: watching channel 680f...`. Then in Buzz `#projects`, from your account:

```
idea: A tiny CLI that prints today's date and time in Louisville
title: Louisville clock CLI
repo: bryanwills/agent-sandbox
```

Within a minute the chief posts `P0001 received`. Then `skip research P0001` (test only). Within the
next minutes: `ssh little-creek 'kubectl -n agent-jobs get jobs'` shows a `plan-p0001-...` Job, and the chief
posts `P0001 plan ready for your approval` with a draft PR link in `agent-sandbox`. Reply `approve P0001`.
Build Jobs run one task at a time and the chief posts `P0001 done: N draft PRs`. None of them merged,
none touched main. Finally test the brakes: `pause`, `status`, `resume`, `stop all`, `resume`.

### Phase 6: Nexus bridge (netcup)

```bash
CHIEF=<chief pubkey from Phase 5>; RTAG=<runner sha-...>
ssh netcup "RUNNER_TAG=$RTAG CHIEF_PUBKEY_HEX=$CHIEF bash -s" < docs/agent-pipeline/reference/scripts/netcup-bridge-setup.sh
scp docs/agent-pipeline/reference/services/nexus-bridge/{bridge.py,Dockerfile,compose.yml,requirements.txt} netcup:/opt/stacks/nexus-bridge/
ssh netcup 'cd /opt/stacks/nexus-bridge && docker compose up -d --build && docker compose logs --tail=5'
ssh netcup 'cd /opt/stacks/nexus-bridge && docker compose exec -T nexus-bridge buzz channels join --channel 680f4894-9496-4930-bfc8-1c940882ad24'
```

If the join is refused (`#projects` is private), add the bridge in the Buzz app: `#projects` > Members > Add,
paste the bridge pubkey the setup script printed.

Tell the chief about the bridge: a small PR `claude/agent-pipeline-p6-bridge-key` that puts the bridge
pubkey into `BRIDGE_PUBKEY_HEX` in `gitops/buzz-agents/configmap-chief.yaml`, then
`ssh little-creek kubectl -n buzz-agents rollout restart deploy/chief-of-staff` after the merge syncs.

**Connect clients.** The MCP URL is `http://<netcup Tailscale IP>:8097/mcp` with header
`Authorization: Bearer <BRIDGE_TOKEN>`; read the token on netcup with
`ssh netcup grep BRIDGE_TOKEN /opt/stacks/nexus-bridge/.env` and paste it only into the client settings.
- **OpenCode on the Mac:** add it as a remote MCP server in `~/.config/opencode/opencode.json(c)`; check
  https://opencode.ai/docs for the current MCP config key in your version. Then you can say "send this idea
  to the chief" from OpenCode.
- **Nexus (Flutter):** add a "Send to chief" action. If the app has no MCP client yet, call the REST shim:
  `POST /api/ideas {"idea": "...", "title": "...", "repo": "..."}` and `GET /api/results?hours=12`, same
  bearer header. Voice notes go through Nexus speech-to-text first. Approvals stay in Buzz.

**Verify:**

```bash
TS=$(ssh netcup 'grep ^TS_IP= /opt/stacks/nexus-bridge/.env | cut -d= -f2'); TOK=$(ssh netcup 'grep ^BRIDGE_TOKEN= /opt/stacks/nexus-bridge/.env | cut -d= -f2')
curl -s -o /dev/null -w "no token: %{http_code}\n" "http://$TS:8097/api/results"
curl -s -H "Authorization: Bearer $TOK" "http://$TS:8097/api/results?hours=24"; unset TOK
curl -sm5 http://152.53.82.233:8097/api/results || echo "public IP closed (good)"
```

Expected: `no token: 401`, then recent chief results, then the public IP refuses.

### Phase 7: Schedule, quiet hours and the kill switch

Nothing new to build; this phase proves the controls work and writes them down.

1. Quiet hours: edit `schedule.yaml` in `gitops/buzz-agents/configmap-chief.yaml` (PR), for example
   `start: "23:00"`, `end: "07:00"`. After the merge: `ssh little-creek kubectl -n buzz-agents rollout restart deploy/chief-of-staff`.
2. Drill at 23:05: post an idea, confirm no Job starts (`kubectl -n agent-jobs get jobs`), post
   `overnight on`, confirm a Job starts, post `overnight off`.
3. Digest: next morning at 07:30 one "Morning digest" message lists what changed overnight. No other
   posts arrived overnight except results.
4. Kill switch layers, fastest first:
   - Buzz: `stop all` (deletes agent Jobs, pauses the queue).
   - Cluster, if the chief itself misbehaves (turn off Argo self-heal first or it scales the chief back up):

     ```bash
     ssh little-creek 'kubectl -n argocd patch app buzz-agents --type merge -p "{\"spec\":{\"syncPolicy\":{\"automated\":null}}}"
     kubectl -n buzz-agents scale deploy/chief-of-staff --replicas=0
     kubectl -n agent-jobs delete jobs -l app.kubernetes.io/managed-by=chief-of-staff'
     ```

     Undo: `kubectl -n argocd patch app buzz-agents --type merge -p '{"spec":{"syncPolicy":{"automated":{"prune":true,"selfHeal":true}}}}'`.
   - GPU: `ssh ai-nuc sudo systemctl stop ollama` (Jobs then fail fast and the chief posts one blocked message).
   - GitHub: suspend the App at https://github.com/settings/installations (all tokens stop working).

### Phase 8: Devcontainers per repo (when a repo needs more than Node and Python)

For a repo with `.devcontainer/devcontainer.json` (Flutter, Rust, and so on):

1. In that repo, add `.github/workflows/devcontainer.yml` using `devcontainers/ci@v0.3` [20] with
   `imageName: ghcr.io/bryanwills/<repo>-devcontainer`, `cacheFrom` the same, `push: always`, on pushes to main.
2. In `chief.py`, add a `devcontainer_images` map to `schedule.yaml` (`"bryanwills/mealforge": "ghcr.io/bryanwills/mealforge-devcontainer:sha-..."`).
   When a Job's repo is in the map, use that image for the main container and add an init container from
   `agent-worker` that copies the toolbox into a shared `emptyDir` at `/opt/agent`: the OpenCode binary,
   `gitleaks`, `worker.sh`, `/etc/opencode`, `/etc/git-hooks`, `/etc/gitleaks`. Set `PATH=/opt/agent/bin:$PATH`
   and run `/opt/agent/bin/agent-worker`. Find the real OpenCode binary path first:
   `docker run --rm --entrypoint sh ghcr.io/bryanwills/agent-worker:<tag> -c 'readlink -f "$(command -v opencode)"'`.
   If it resolves to a Node script, the devcontainer needs Node, or install OpenCode with its standalone installer in the toolbox step instead.
3. The devcontainer image must run as a non-root user and work with a read-only root filesystem
   (write only to `/home/dev`, `/tmp` and the workspace), or that repo's Jobs will fail Pod Security.

**Verify:** a build Job for that repo runs the repo's own test command (for Flutter, `flutter test`) inside the devcontainer image and opens a draft PR.

### Phase 9: Retire chat workers and harden

- Remove `statefulset-worker.yaml` and `service-worker.yaml` from `gitops/buzz-agents/kustomization.yaml` (PR).
  Keep the `worker-0`/`worker-1` keys in the Secret for now; delete them later only if you decide to.
- Update `gitops/buzz-agents/personas/chief-of-staff.md` to describe the commands in section 4.
- Ask the chief to watch itself: add an ntfy alert when the chief restarts more than 3 times in 10 minutes
  (Argo CD notifications or a tiny CronJob reading `kubectl get pod` restarts).
- Rotate the GitHub App private key yearly (generate new, replace the Secret, delete old key on GitHub).
- Measure before raising `max_concurrent_jobs`: compare Job durations at 1, 2 and 3.

## 7. Safety summary

- Secrets never in git: gitleaks with the Nostr rule in the worker image (pre-commit and pre-push hooks
  system-wide), a second scan in `worker.sh` before every push, CI `secret-scan` on every push and PR, and
  `.gitleaks.toml` plus pre-commit in each repo.
- Workers: non-root, read-only root filesystem, all capabilities dropped, no service account token,
  restricted Pod Security, 2 CPU / 4 Gi / 10 Gi disk limits, a deadline per Job, no retries without the chief.
- Network: workers reach DNS, Ollama, SearXNG and public HTTPS only. Not the tailnet, not the cluster API,
  not private ranges, not the Buzz relay.
- Credentials: one-hour GitHub tokens per Job, scoped to one repo, in a per-Job Secret that is deleted with
  the Job. The App private key is only in the chief's pod. No Nostr keys in workers.
- Model output can't push or call GitHub: OpenCode denies `git push`, `gh`, `--no-verify`, hook changes and
  environment dumps. `worker.sh` pushes only the Job's own `claude/...` branch and only after the scan.
- Human in the loop: only your pubkey approves; the bridge can't. Agents never merge, never create repos.
- Prompt injection: SOUL.md and every prompt say text in pages and files is data, not instructions.

## 8. Open questions for you

1. **Overnight work vs quiet hours.** You wanted agents working while you sleep, and the brief asked for
   heavy GPU work off overnight once the rig is in your bedroom. Default here: quiet hours on, 23:00 to 07:00,
   with `overnight on` per night. Should quiet hours stay off until the rig actually moves?
2. **GitHub plan.** Rulesets on private repos need GitHub Pro. Is your account on Pro?
3. **First real repo** for the App after `agent-sandbox`: MealForge, Nexus, or another?

## 9. Known gaps

- I could not run any of this against your cluster or relay; it is checked against source and docs only.
  The chief's state machine has an offline test (`test_chief.py`, passes).
- `buzz messages send` output field for the new event id is assumed to be `id` or `event_id`. If neither,
  thread replies fall back to top-level posts; fix by reading `buzz messages send --help` on the pod.
- Reddit and YouTube may block or rate-limit research fetches from the cluster's IP. The research prompt
  still requires them; if they fail, the pass reports fewer sources and the 50-source rule keeps the
  project in research until another pass fills the gap.
- The Nexus Flutter app's MCP support is unknown; the REST shim covers it.
