# PROJECT_STATE.md — Read This First

**Purpose:** This file is the single source of truth for cross-tool, cross-session AI continuity on Bryan's LLC / AI infrastructure / product portfolio. Any AI agent (Claude Code, Claude Desktop, Cursor, claude.ai, whatever comes next) opening this repo should read this file FIRST, before doing anything else, to pick up exactly where things left off with zero re-explaining.

**Convention:** Whichever tool/agent touches this project last updates this file before ending its session. Keep entries factual and dated. Don't delete history, mark it superseded instead. This is a state file, not a knowledge base, keep it lean; deep detail belongs in the docs/ folder or the relevant repo.

Last updated: 2026-12-23 ET (Claude, Claude Duet thread: business notes added under docs/business/ on branch claude/business-update-2026-12-23; §2 refreshed with LLC status. Previous entry: 2026-12-20 16:10 ET (Claude on ai-nuc — Buzz agent swarm Phase 2 complete: image `ghcr.io/bryanwills/buzz-agent-runner:latest` built and pushed. Phase 3 identities generated and committed to gitops/buzz-agents/secret.yaml. Phase 4 ArgoCD sync pending — requires kubectl on littlecreek from Mac (`ssh little-creek`). Read §5c.))

---

## 1. Who Bryan Is / Working Style

- Senior IT Global Operations Infrastructure Cloud Engineer & Developer at Arvato (SCS Group), remote from Spring Mill, KY
- 21+ years IT infrastructure, ~8 years self-taught dev
- AuDHD (diagnosed March 6, 2026); documenting this build publicly as neurodivergent entrepreneurship content, to show what's possible and help others in the community
- Do not change configs/setups unless necessary; ask first if in doubt
- Wants full remediation paths in every technical answer (cause, complete fix, verification), not diagnostics-then-wait
- Documentation-as-code, updated daily, not after the fact
- Standing architecture principle: **stateless compute, stateful data separation** — this file exists because of that principle

---

## 2. LLC Formation

- Forming an LLC in Kentucky, targeting Jan 1, 2027 operational deadline (moving faster where possible)
- Naming: still undecided. Rejected: personal-name, geographic, and app-name-derived options, and every "Forge/Loop/Anvil/Sovereign/Loomwork" style name tied to app branding. Candidate under consideration: Neuro-prefixed (Neuroloom, Neurapath) or something wholly disconnected from app names — **open decision, do not assume a name is locked in**
- One brand candidate specifically for the ND-assistant angle: "Neuro Inclusion AI" → neuroinclusiveai.com (kept separate from OpenJarvis product name; privacy/transparency as core values)
- Repo: `github.com/bryanwills/office-plans`, this repo, git-versioned MkDocs site

- **Update 2026-12-23 (supersedes the naming bullet above):** Wired Different Labs LLC was picked Dec 1 and Dec 3; Northwest order saved, NOT submitted. Dec 5 conflict check found a PA LLC using the same name for ADHD apps/coaching plus a live "Differently Wired" trademark; recommendation was to switch. New-name shortlist waiting on Bryan. Jan 1 plan (Google Doc "Business Ready by January 1") recommends a delayed effective date of Jan 1, 2027. Apple developer account paid; org enrollment uses the legal name. MealForge public name undecided (live Play app uses "MealForge"; case study picked Emberplate). Business notes, tester program, marketing, activation codes and app GPU: `docs/business/`.

## 3. Business / Product Portfolio (all under the eventual LLC, solo dev + PM)

| Project | What it is | Status |
|---|---|---|
| **OpenJarvis** (aka Neurodivergent Jarvis, picoclaw/tinyclaw/nanoclaw) | Local-first ND executive-function command center. Fork: `github.com/bryanwills/OpenJarvis`. Sits between Stanford OpenJarvis and the walk-in / spoken-brief / wall-HUD loop on jarvis-agent.tech, **without** Marvel branding or their agent names. Voice like Claude conversation mode. Dashboards: ND app, paper trading, infra, content. HIPAA therapist↔psychiatrist summary idea is a later, separate track. Brief: `docs/infrastructure/openjarvis-command-center.md` | Forked 2026-09-06; waiting on 3090 Ti first power-on |
| **MealForge** | Recipe-to-grocery-list app: select/scale recipes, consolidate ingredients, order via Kroger/Walmart. Spoonacular for recipe data, Kroger has a real dev API, Walmart does not (seller-only) | Prototype built (React), DB schema design in progress (unit measurement variability: pinch/tsp/tbsp/cup, quantity, ingredient, substitutions) |
| **LinguaBridge** | Live AI-translated video call app. pnpm monorepo, Next.js 16, TypeScript, Tailwind v4, Supabase, LiveKit, `TranslationProvider` abstraction | Scaffolded, delivered as zip w/ git history |
| **Day trading bot** | Multi-asset (equities/options via IBKR + Alpaca, crypto via Coinbase/CCXT, prediction markets via Kalshi/Polymarket) AI-assisted trading, paper first (30-45 days min data before real money). Two signal patterns: (1) periodic multi-factor scoring (news, geopolitics, prediction-market sentiment) via a local LLM signal service (Qwen3.8:27B), advisory only; (2) verified-news-catalyst momentum pattern (fast-moving event → multi-source credibility check → sized entry → tiered exit), still approval-gated, not autonomous. Architecture plan (ApexAlgo evaluated as reference, not reused — no OSS license, crypto/CCXT-only on its own so no IBKR/Alpaca support; CCXT itself, MIT-licensed, is reused directly for the Coinbase leg): `docs/trading/apexalgo-evaluation.md`. Explicitly **out of scope**: Schwab DCA holdings (do not touch), Roth IRA (unfunded, not for active trading), Tangem cold wallet (manual only, never automated). Hard rule: paper only, human approval gate, no auto-execution until validated | Alpaca + IBKR + Coinbase + Kalshi + Polymarket accounts open; architecture plan updated 2026-09-07 with full asset scope; **freqtrade fork should be retired** — crypto-only mismatch against the equities brokers, though its CCXT dependency is being reused for Coinbase specifically |
| **Buzz Agents** | Agentic AI coordination platform (Nostr-based, Block/Jack Dorsey's company). Correct architecture: ONE self-hosted Buzz instance with per-project channels (OpenJarvis, MealForge, LinguaBridge, trading bot, Open Brain), not separate deployments per project | Planned, not yet deployed |
| **Open Brain / Second Brain / LLM wiki** | Personal knowledge ingestion pipeline — Ollama + Supabase, "second-me" LLM wiki concept, feeds from the reading-pipeline (browser tab/article summarizer) | Planned |
| **Drone services business** | Separate planned side business | Domain naming / pre-launch practice stage |
| **Technical blog** | Public documentation of the ND-entrepreneurship build-in-public process — this is the content strategy for showing "what neurodivergent people can do." Ties to bryanwills.dev migration below | **Newly prioritized** (2026-08-25) — a manager at Arvato raised wanting AI-generated infra training material in a meeting; Bryan wants to point to this blog as a live, working example of exactly that |

## 4. AI Infrastructure (the part that runs all of the above)

### 4a. Cross-tool memory / continuity (why this file exists)
- Core realization: Claude via API key in Cursor does NOT share memory with Claude Desktop or claude.ai — separate memory stores, same underlying model. This was a real gap in understanding, now corrected.
- Goal: whatever agent Bryan is using (preference: Claude Code) picks up exactly where he left off, on whatever machine, with zero re-explaining or reindex wait.
- Researching mem0 / mempalace (GitHub) as memory architecture patterns.
- Wants to eventually run multiple local models (Ollama, LM Studio) as a MoE-style research approach, but keep each model's output separate at first, don't merge prematurely.
- Explicitly does NOT want manual export/import as the workflow — wants this closer to automatic.
- **This file is the interim, human-controlled solution to that gap** until something more automatic exists: every tool reads it first, every tool updates it last.

### 4b. Hermes Agent (24/7 gateway)
- Nous Research's Hermes Agent, config at `~/.hermes/config.yaml`
- Runs Gmail MCP, Slack, Ollama as local model provider
- Multi-device priority: whichever device is active/most powerful takes priority (ai-pi → MacBook Pro → future AI PC → server), others standby
- **Hermes is the confirmed gateway going forward, NOT OpenClaw.** OpenClaw was configured once early on and never used since — do not suggest migrating to OpenClaw or imply it was ever the plan.
- **Install method: curl, NOT pip.** pip install for Hermes is deprecated/wrong — this has been given as incorrect advice before (once by Cursor/Sonnet 4.5). Always verify current install docs before advising on this.
- Gmail integration via Hermes/himalaya was abandoned — Claude handles Gmail cleanup directly instead (see gmail-cleanup work)
- In-progress (as of Aug 22 night): connecting Claude Desktop on MacBook Pro via SSH to the netcup VPS to configure Hermes there. Last attempt accidentally used Cursor/Sonnet 5 medium instead of Claude Desktop — needs to resume via Claude Desktop once SSH config is set. OK to wipe/restart the Hermes setup on the VPS + MacBook gateway side from scratch if needed.

### 4c. ai-pi
- Raspberry Pi 5, NVMe boot, running Ollama + openclaw (legacy name only — not the active gateway, see 4b) as local AI assistant node

### 4d. AI inference scheduler research (ai-scheduler-research)
- Original idea: meta-scheduler above exo-labs — profiles compute nodes (VRAM, CPU, PCIe topology), classifies incoming tasks by demand, routes to best-fit resource (heaviest task → highest-bandwidth GPU, lightest → Pi/VPS CPU)
- Prior art to study: RouteLLM, Mixtral MoE internal routing
- Secondary/future research track: NVMe APST power-state disabling + nbd-vram kernel bypass (io_uring NBD or Linux HMM) to push VRAM-as-swap latency toward NVMe-class — graduate-level kernel work, deliberately separated from the near-term scheduler project
- Build order: prove scheduler concept with plain Ollama + exo first, THEN layer in memory innovations

### 4e. Claude Code tooling
- Private `claude-config` repo on GitHub Enterprise, symlinked into `~/.claude/`
- Two custom skills: `infra-remediation`, `nvim-dotfiles-context`
- Beads (`gastownhall/beads`, Dolt-backed) identified as a candidate for structured cross-machine task memory — worth revisiting for this same continuity problem

### 4f. AI-NUC file transfer + local RAG ingest (done 2026-09-12) — read this before touching the NUC's Samba/embedding setup

**Full technical detail, install steps, verification, and troubleshooting:
`docs/infrastructure/ai-nuc-smb-mount.md`. This entry is the pointer + the
handoff state; that doc is the source of truth, don't duplicate it here.**

- **What's live:** the AI-NUC's `~/ingest` (drop folder) and `~/office-plan`
  (working tree, inspection only) are mounted on the MacBook Pro at
  `~/AI-NUC/<share>` via SMB over Tailscale, auto-mounting at login and
  self-healing every 5 min. Anything dropped into `~/AI-NUC/ai-nuc-ingest/inbox/`
  is picked up by a NUC-side `systemd --user` watcher, logged to a JSONL
  manifest, and — as of this session — **actually embedded** (nomic-embed-text
  via Ollama into a local `sqlite-vec` store at `~/ai/embeddings.sqlite3` on
  the NUC) so it's semantically searchable with
  `~/ai/venv/bin/python ~/ai/scripts/embed-query.py "question"`. Verified
  end-to-end multiple times this session.
- **SSHFS was evaluated and rejected** (Mac's sshfs binary is Intel-only on
  this arm64 machine; macFUSE has no loaded kext and would need Recovery
  mode + Reduced Security + reboot with no maintained Apple Silicon story).
  Don't suggest reviving it.
- **The `office-plan` repo is explicitly NOT synced over this mount.** Both
  machines have independent git clones of the same GitHub origin; git is the
  sync channel. The `ai-nuc-office-plan` share is for inspection/one-off
  drops only — do not build a workflow that edits the same repo file from
  both sides over SMB.
- **Three real bugs were found and fixed during setup (all documented in the
  doc's troubleshooting table, root cause included):** Samba silently not
  listening on the Tailscale interface despite reporting "active" (interface-
  scoped binding doesn't work against Tailscale's point-to-point `/32`s —
  fixed by binding `0.0.0.0` and enforcing access via `hosts allow`/`deny`
  instead); Finder's `NetAuthAgent` mount path hanging indefinitely instead of
  reading the Keychain (fixed by mounting via `mount_smbfs` directly, under
  `~/AI-NUC/<share>` since `/Volumes` needs root); and an inotify/argv pair of
  bugs that silently double-embedded every file and made every file report
  "no extractable text" (both fixed, both verified).
- **Local `sqlite-vec` was chosen over Open WebUI's built-in knowledge
  collection deliberately** — it's the same shape of pipeline the §3
  "Open Brain / Second Brain" entry already plans (Ollama + Supabase,
  currently *Planned*), just pointed at a lighter store for now. Treat this
  as that project's working seed, not one-off convenience.

**Handoff — what's actually done vs. still ahead, corrected after finding
uncommitted work already sitting on the AI-NUC's own working tree:**

A prior session (on the NUC directly, not this one) had already written
three docs there that were never committed or pushed — invisible to any
other machine/agent until this update found and committed them:

- **`docs/infrastructure/honcho-ai-nuc-setup.md`** — **executed 2026-09-13
  (supersedes "plan only")**. Honcho is running on ai-nuc at
  `/opt/stacks/honcho` (symlink onto `/mnt/ai-data/stacks/honcho`). API
  healthy at `:8000`. Local Ollama only: Deriver/etc on `qwen3.5:9b`,
  embeddings `nomic-embed-text` at 768-d (no cloud key; elkimek
  `setup.sh` + `~/honcho` path was not used). Mac Hermes pointer
  **done 2026-09-13**: tracked file is `~/.config/.honcho/config.json`,
  with `~/.honcho` → `~/.config/.honcho` so Hermes can find it.
  Installer (already run): `scripts/macbook/install-honcho-config.sh`.
  Detail: that same doc, plus `stacks/honcho/README.md`.
- **`docs/infrastructure/openwebui-traefik-dynamic.yml`** — a Traefik dynamic
  config to expose the NUC's OpenWebUI publicly at
  `openwebui.bryanwills.dev` through the netcup VPS's existing Traefik,
  over Tailscale (not the public internet directly) — same pattern as
  Buzz's fix in §5c. **Template only — has placeholder `100.x.x.x`/`PORT`
  values, not yet filled in or applied.**
- **`docs/infrastructure/eGPU/ai-nuc-egpu-buildlog.md`** — see §5a-now,
  already folded in above.

As of 2026-09-13: Honcho is installed and healthy. The OpenWebUI Traefik
template is still a template. Buzz (`buzz.bryanwills.dev`) is still the
MacBook onboarding leftover from §5c — Bryan is handling that in a
separate Mac chat window; do not start Buzz work from the NUC unless he
asks again. "The gmail mcp" is still ambiguous (Hermes already runs one
per §4b) — ask rather than assume.

---

## 5. Physical / Cloud Infrastructure

### 5a. Office build-out (Bullitt County, 500-750 sq ft)
- AI inference server: AMD Ryzen AI Max 128GB Strix Halo box
- AI dev workstation/NAS: custom AMD X870E Glacial build — Ryzen 9 9950X3D, Radeon AI PRO R9700 32GB, 128GB RAM expandable to 256GB, tiered NVMe (2x Gen5 1TB RAID1 boot, 2x Gen4 4TB RAID1 active, 2x Gen4 1TB scratch) + 4x enterprise HDD RAIDZ2 archive
- OPNsense routing, two-switch aggregation, bonded 40G DAC uplinks
- Desk: multi-monitor command center is intentional (wall HUD + several desk screens), not a later nice-to-have
- Interim plan: Mac Mini M4 Pro 48GB (headless AI server) + TB4 NVMe SSD + TB4/TB5-to-10G adapters, until the custom build is complete

### 5a-now. eGPU bridge + "NUC" — **WORKING as of 2026-09-08** (status corrected 2026-09-12; supersedes "nothing powered on" / "Thunderbolt 5" below, which were both wrong as of this update)

- **Minisforum MS-01** ("the NUC", "ai-nuc") — i9-13900H, 64GB RAM, 1TB SSD, Ubuntu 24.04.4 LTS. Arrived and is up, headless, `multi-user.target`, driven over SSH (wired + Tailscale).
- EVGA GeForce RTX 3090 Ti FTW3 Ultra 24 GB (Ti = 12V-2x6, not dual 8-pin)
- **Corsair RX1000 PSU** + Corsair Type 4 special power adapter for the 3090 Ti (correction — prior note said RM1000x; RX1000 is correct per Bryan 2026-09-07)
- Minisforum DEG2 V2 eGPU dock, connects via **Thunderbolt 4** (**not** Thunderbolt 5 — the prior note was wrong; corrected per the MS-01's actual dual-TB4-port hardware, confirmed in `docs/infrastructure/eGPU/ai-nuc-egpu-buildlog.md` §6). 40 Gb/s negotiated.
- **Working and confirmed as of 2026-09-08** — `nvidia-smi` shows the 3090 Ti at 24564 MiB VRAM; Ollama 0.33.3 sees CUDA 8.6, 23.8 GiB available; `llama3.2:3b` benchmarked at ~257 tok/s decode, `qwen3.8:27b` at ~51 tok/s. **This unblocks OpenJarvis and the Hermes tool-calling gap (§4b) — GPU is no longer the blocker.**
- **The bring-up was not trivial — a real "fallen off the bus" NVIDIA/Thunderbolt race condition was root-caused and fixed** (GSP firmware timing vs. the DEG2's Thunderbolt tunnel init order). Full root cause, the fix (kernel params, `egpu-bind.service`, driver flags), and the recovery procedure for future reboots/updates: `docs/infrastructure/eGPU/ai-nuc-egpu-buildlog.md`. **Read that file's §1 before rebooting this machine or running `apt upgrade`** — the fix is fragile and documented recovery steps exist for exactly this reason.
- Model ceiling for the 24GB card: comfortably fits up to ~32B at Q4 (`qwen3.8:27b` fits at 17GB); do **not** attempt `llama3.1:70b` (~40GB at Q4, won't fit).
- OcuLink upgrade path (PCIe 4.0 x4, ~64Gb/s, fewer Thunderbolt driver bugs) is documented as a future step in the same build log, not yet done — needs confirming whether the MS-01's x16 slot is actually free first.
- Models on `/Volumes/OllamaDrive` (external exFAT, shared with the MacBook Pro) — Ollama model blobs only, never container/VM storage (exFAT has no sparse files or journaling).
- **Stateful disk on ai-nuc (2026-09-13):** second SanDisk Extreme 55AE serial `...323735`, ext4 label `ai-data`, mounted `/mnt/ai-data`. `/opt/stacks` and `/opt/backups` are symlinks onto it. First SanDisk (`OllamaDrive`, serial `...363436`) was left connected and was never formatted.
- Target model: Qwen3.8:27B via Ollama — used for OpenJarvis/Hermes tool-calling AND as the trading-bot signal service (see `docs/trading/apexalgo-evaluation.md`), same GPU serves both.
- Planned dual-use: this rig will be physically transported between home and work once operational, for local-AI work on a separate work-owned homebrew app — that work is out of scope for this repo (public, personal/LLC docs only) and will not be documented here.
- This is how local agents get a GPU without a hosted-model bill. Broader build log (hardware inventory, benchmarks): `docs/infrastructure/eGPU/ai-rig-build-log.md`. Focused failure/fix/recovery deep-dive: `docs/infrastructure/eGPU/ai-nuc-egpu-buildlog.md` (a different, complementary file — don't merge or treat one as superseding the other).

### 5b. Domains
| Domain | Registrar | Status |
|---|---|---|
| bryanwills.dev | Squarespace, ~$12/yr | Currently → Little Creek (38.45.65.66). **Migrating A record to netcup (152.53.82.233).** Google Workspace email active via Name.com. |
| bryanwills.org | Squarespace, ~$12/yr | Apex still AT&T `99.125.236.29`. **Done 2026-09-18:** `ollama.bryanwills.org` A → netcup `152.53.82.233`. Why that IP: Squarespace is the phone book; Netcup terminates public :443; Tailscale is the private hop to the NUC. See `docs/infrastructure/ollama-public-https.md`. |
| bigbraincoding.com | Namecheap, expires 2027-06-16 | Active |
| bryanwills.xyz/.io/.net/.tech | — | Previously owned, expired |

### 5c. VPS migration: Little Creek → netcup

**Update 2026-11-29 (Claude Code, Nexus session):** Buzz relay on netcup had been recreated without `compose.traefik.yml` (domain 502, public `:3000` open again). Re-applied with `docker compose -p buzz-prod --env-file .env -f compose.yml -f compose.traefik.yml up -d`; domain is 200 and `:3000` is closed. `run.sh` still omits the override, fix pending. Dev Buzz stack (keycloak OOM loop) approved for stop, not yet stopped. Agent swarm plan (local Ollama only, workers on littlecreek k3s): `docs/infrastructure/stacks/buzz/AGENT-SWARM-PLAN.md`. Kokoro TTS now runs on ai-nuc `:8880` (CPU) for the Nexus iOS app. Later the same night: littlecreek reachable again via `ssh little-creek` (public IP, root, `~/.ssh/littlecreek`; Tailscale SSH denied by policy). Fixed Argo CD ApplicationSet controller crash loop (missing CRD, installed server-side for v3.5.3). GitOps for the swarm added: `gitops/` (Argo CD app-of-apps + `buzz-agents` Kustomize), `images/buzz-agent-runner/` + GHCR workflow. Master plan: `docs/infrastructure/stacks/buzz/implementation_plan.md`. **2026-11-30:** MCP hub live (`docs/infrastructure/stacks/mcp-hub`, Tailscale-only `100.90.171.127:8096`, host networking); Google (Gmail, Drive, Calendar, Docs, Sheets, Tasks) authorized via `workspace-mcp`; old gongrzhe Gmail token was dead (`invalid_grant`, Testing-mode 7-day expiry) and that server was dropped from the hub. Hermes moved to ai-nuc GPU (`qwen3.5:9b`); a restart exposed a placeholder `BUZZ_PRIVATE_KEY` in `~/.hermes/.env` that blocked startup, so the `BUZZ_*` lines are commented out until Phase 3 identities exist (backups `config.yaml.bak.20261130_*`, `.env.bak.20261130_*`). Hermes still uses its own broken gongrzhe Gmail MCP. Tailscale name for netcup is `netcup-gateway.taild5c0d3.ts.net`.

**Status as of 2026-10-03 19:10 ET (k3s up, Argo not moved):** `sudo k3s kubectl get nodes -o wide` shows `littlecreek` `Ready`, role `control-plane`, `v1.36.5+k3s1`, Ubuntu 24.04.5 LTS, kernel `6.8.0-31-generic`, containerd `2.3.4-k3s1.36`, internal IP `100.85.240.30`, no external IP. From netcup, public `:6443`, `:10250`, `:80`, `:443`, and `:8081` are closed. Tailnet `:6443` is open. `:8081` is still closed because Argo CD is not installed here yet. `argo.bryanwills.dev` still proxies to ai-nuc `100.73.71.29:8081`. Tailscale’s recorded OS hostname is still `bryanwills`; the Kubernetes node name is `littlecreek`. Netcup still cannot Tailscale-SSH to this node.

**Argo CD cutover (done 2026-10-03 19:24 ET):** littlecreek serves HTTP 200 on `100.85.240.30:8081`. netcup `/opt/stacks/traefik/dynamic/argo.yml` points there, and Traefik's live connections are to that address. `https://argo.bryanwills.dev` returns HTTP/2 200. Public `:8081`, `:6443`, `:80`, and `:443` on `38.45.65.66` are closed. Bryan logged in, changed the admin password, and deleted `argocd-initial-admin-secret`. ai-nuc `k3d cluster list` shows `gitops` `0/1` servers and port `8081` is not listening. Do not restore Compose apps or Vaultwarden onto littlecreek.

**Status as of 2026-10-03 evening (Cursor on netcup, post-reimage, superseded by the k3s note above):** the panel reinstall happened. Probed from netcup, not by logging in (Tailscale SSH from `netcup-gateway` is denied by tailnet policy). Public `:22` answers `OpenSSH_9.6p1 Ubuntu-3ubuntu13.19`, which is the Ubuntu 24.04 package, so the image is 24.04 rather than 26.04. That matches the fallback if the panel had no 26.04 image. Public `:80` and `:443` are closed. Tailscale node `littlecreek.taild5c0d3.ts.net` (`100.85.240.30`, tags `tag:ai`, `tag:prod`, `tag:vpn`) was created 2026-10-03 19:23 UTC and is online. The old address `100.79.184.46` does not answer. OS hostname reported to Tailscale is `bryanwills`. k3s was not up at that check. The 63G backup at `/opt/backups/littlecreek-final-2026-10-03` is still on netcup.

**Status as of 2026-10-03 afternoon (Cursor on netcup, live check, superseded by the evening note above):** the container copy is done. Netcup (`gateway`, 152.53.82.233, disk 5% of 2TB) is running the Little Creek app set plus Buzz, Ghost, OneDev, and the Ollama/Argo TLS front doors. Public A records for the moved hostnames resolve to netcup, including `@`, `www`, `vault`, `keys`, `docs`, `blog`, `git`, `n8n`, `links`, `docmost`, `grafana`, `graylog`, `loki`, `status`, `dashy`, `homepage`, `it-tools`, `draw`, `dns`, `code`, `portainer`, `gist`, `ansible`, `auth`, `matomo`, `onedev`, `argo`, and both website apexes. MX for bryanwills.dev and bigbraincoding.com is still Google. `affine.bryanwills.dev` and `gateway.bryanwills.dev` have no A record. Vaultwarden’s sqlite on netcup is newer (2026-10-01) than Little Creek’s (2026-09-04).

**Not migrated, and why:** Authentik’s database directory is empty on both hosts (88K) — there was no vault of users to move, and it was correctly left stopped. Matomo’s files and MySQL are on netcup at `/opt/stacks/matomo` (289M) and the stack is still stopped, matching Little Creek. GitLab CE was never on Little Creek. Skeleton compose dirs on Little Creek (authelia, keycloak, mattermost, plausible, tooljet, littlelink, docusaurus, cockpit, openclaw) are kilobytes, not running apps. `hono-todos-postgres` is a stopped container with no data directory. `dns-adblock` is ~97M of lists; Pi-hole itself is already running on netcup, Tailscale :53 only.

**Certificates (done 2026-10-03):** `migrated-stacks.yml` now uses `certResolver: letsencrypt`. All 18 moved names issued, including `affine.bryanwills.dev`. `gateway.bryanwills.dev` also resolves to netcup.

**Final Little Creek backup (done 2026-10-03 13:58 ET):** `/opt/backups/littlecreek-final-2026-10-03` on netcup, 63G, rsync exit 0. Includes `/home/bryanwi09` (45G), `/root` (5.2G, mostly the older `vps_backup_2025-10-05.tar.bz2`), `/etc`, `/var/www` (4.9G), `/var/log` (5.1G), and `/var/lib/docker/volumes` (3.2G). Left on the box on purpose: Docker image layers (48G, re-pullable) and container json logs (138G, 130G of that is Loki). Reimage from the Little Creek panel to Ubuntu 26.04 LTS is unblocked. Do not `rm -rf` the disk from SSH and call it a reinstall.

**Proposed role after reimage (k3s running, Argo CD moved 2026-10-03):** single-node k3s, Tailscale only, no public :80/:443. Argo CD moves here so GitOps does not depend on ai-nuc, which travels. Netcup stays Docker Compose for stateful apps (Vaultwarden, Vault, Ghost, nginx sites, Forgejo, Graylog, databases). Do not install k3s on netcup next to Traefik. A second Compose host is the wrong use of this box: netcup is not short on CPU or disk, and a second Compose copy does not teach the AKS shape Bryan is using at work.

**Status as of 2026-09-27 (Cursor on netcup):** the remaining Little Creek app stacks were copied to `/opt/stacks` and started. Source containers for those apps are stopped. `vaultwarden`, `nginx`, `php-fpm`, and `traefik` were left running on Little Creek. DNS for the moved hostnames still points at `38.45.65.66`, so public traffic stays down until those A records change to `152.53.82.233`. Traefik routes are in `/opt/stacks/traefik/dynamic/migrated-stacks.yml` with the default certificate only. Let's Encrypt is off on those routers until DNS points here (an early attempt was rate-limited because the names still resolved to Little Creek). `docs.bryanwills.dev` stays the ProperDocs site. Docmost is `docmost.bryanwills.dev`. Affine is `affine.bryanwills.dev`. Pi-hole port 53 and rsyslog port 514 listen on the Tailscale address only. Ollama listens on `127.0.0.1:11435` only. Authentik's database directory was empty, so it was not started. GitLab CE was not on Little Creek. Matomo's files and MySQL data are in `/opt/stacks/matomo` and the stack was left stopped, matching Little Creek. Do not wipe Little Creek until DNS is cut over and the new copies are confirmed.

**Status as of 2026-08-30 (major progress, see detailed docs at `docs/infrastructure/stacks/<name>/MIGRATION.md` or `SETUP.md` per stack):**

- **Vaultwarden** — fully migrated, DNS cut over (`vault.bryanwills.dev` → netcup), real Let's Encrypt cert live, login verified via Chrome extension with Yubikey. **Known open issue:** extension logs in but vault data isn't loading — unresolved, Bryan to revisit.
- **Hashicorp Vault** — migrated (was already stopped on Little Creek, no live cutover needed), data integrity verified intact (original 5-share/3-threshold init preserved, did NOT re-initialize), DNS cut over (`keys.bryanwills.dev`), cert live. **Still sealed** — Bryan needs to unseal manually with his existing key shares.
- **Nginx + both websites** (bryanwills.dev, bigbraincoding.com) — fully migrated (data verified byte-identical: 1.7G + 3.3G), DNS cut over for root + www on both domains, one multi-SAN Let's Encrypt cert covering all 4 hostnames, verified live with full TLS chain validation.
- **Traefik** — running on netcup, but its **Docker provider is disabled**: Docker Engine 29.x enforces `MinAPIVersion 1.40` with no backward-compat shim, and Traefik (tested v3.3 and v3.5) hardcodes/defaults to API 1.24 and does not honor `DOCKER_API_VERSION` — a confirmed incompatibility, not a config mistake. All routing on this host is done via Traefik's **file provider** instead (`/opt/stacks/traefik/dynamic/*.yml`), referencing containers by name over the shared `proxy` Docker network. Apply this same pattern to every future stack on this host.
- **Buzz** (new build, not a migration) — deployed at `buzz.bryanwills.dev`, relay+Postgres+Redis+MinIO live, fresh owner Nostr identity generated and configured. **Found and fixed a real security gap during setup:** Buzz's default port 3000 was reachable directly from the public internet, bypassing both Traefik's TLS and `ufw` (Docker's iptables rules ignore `ufw` for published ports) — fixed via a netcup-specific `compose.traefik.yml` override (see `docs/infrastructure/stacks/buzz/`). **In progress as of end of session:** Bryan was mid-onboarding in the desktop app (had to fully clear leftover identity state from an old Aug-22 attempt — turned out to be cached in macOS Keychain, not just Application Support, since a plain app uninstall/reinstall didn't clear it). Last screen seen: agent-integration picker (Claude Code / Codex / Goose) — advised Claude Code, matches Bryan's stated tooling preference. **Not yet confirmed working end-to-end** — pick this up next session.
- **Transfer-method lesson learned:** the first website-data copy attempt piped through `ssh littlecreek | ssh netcup` run locally, which routes data through the local Mac's own connection twice and crawled at ~0.4MB/s. Fixed by a temporary SSH keypair enabling direct netcup→littlecreek `rsync` (~10x faster), removed after. **Reuse the direct-server-to-server pattern for any future large-data stack migration** instead of relaying through the local machine.
- **Repo hygiene finding:** `office-plan` is a **public** GitHub repo and had no `.gitignore` — added one (excludes `.env`, `acme.json`, `.DS_Store`, `site/`). Real secrets (Vault OAuth creds, Buzz DB/Redis/S3/relay keys, etc.) are kept in `.env` files on the servers only, generated fresh, never committed or printed to chat.
- **Not yet decided:** timing for decommissioning Little Creek's now-redundant Vaultwarden/Vault/Nginx — don't delete without asking first (matches Bryan's standing "ask before removing" preference).

**Old (being retired):** Little Creek Hosting, 38.45.65.66, 16 cores/32GB/320GB NVMe, ~$14/mo. Currently having OS/boot issues. Bitwarden browser extension broken (root cause: DNS/cert path, not Vaultwarden itself — `vault.bryanwills.dev` works fine via direct browser access, only the extension's connection is affected). **Superseded by DNS cutover above** — extension should reconnect to netcup now, though data-loading issue noted above is still open.

**New (target):** netcup VPS 8000 G12, Manassas VA, 152.53.82.233. 16 vCore KVM, 64GB DDR5 ECC, 2TB NVMe, 10GbE, DDoS protection. €52.82/mo, 0-month billing (no prepay trap). Deployed, being reinstalled to Ubuntu 26.04 UEFI amd64. Joins Tailscale alongside ai-pi, MacBook Pro, bryanwills.dev.

**Folder structure standard (applies to ALL Docker stacks on netcup):** `/opt/stacks/<service-name>/` — e.g. `/opt/stacks/traefik/`, `/opt/stacks/vaultwarden/`, `/opt/stacks/nautobot/`. Backups go in the parallel `/opt/backups/<service-name>/`. This convention is already proven on infrapoc (Nautobot, NetBox) — reuse it exactly on netcup.

**Docker stack being migrated (from bigbraincoding-vps framework, reused/modernized, not rebuilt):** Traefik v3, Portainer, Vaultwarden, Authentik, GitLab CE, N8N, Code-Server, Linkwarden, Forgejo.

**Migration sequence (do not skip steps or reorder):**
1. Ubuntu 26.04 installed and hardened on netcup, Tailscale joined
2. Recreate stacks under `/opt/stacks/<name>/` — start with Traefik + Portainer + Vaultwarden first (Vaultwarden is the one causing daily pain, prioritize it)
3. For each stack: copy the existing docker-compose.yml + `.env` + named volumes/bind-mount data from Little Creek to netcup (`rsync` over Tailscale, container stopped on source during final sync to avoid data drift)
4. Confirm `vault.bryanwills.dev` resolves and logs in correctly on netcup **before** touching DNS — test via a temporary `/etc/hosts` entry (`152.53.82.233 vault.bryanwills.dev`) on the MacBook
5. Lower Squarespace DNS TTL to 300s, wait ~1 hour for propagation headroom
6. Flip A records in Squarespace (see table below)
7. Confirm Bitwarden browser extension reconnects (should be automatic within minutes once DNS resolves to netcup and cert is valid there)
8. Migrate remaining stacks (Authentik, GitLab CE, N8N, Code-Server, Linkwarden, Forgejo) one at a time, same copy-then-cutover pattern
9. Once everything is confirmed stable on netcup: wipe Little Creek, rebuild fresh, repurpose as secondary/backup
10. Restore Squarespace TTL to 3600 once migration is confirmed stable

**DNS records to set in Squarespace (after netcup stacks are confirmed working, per step 6):**

| Type | Name | Value |
|---|---|---|
| A | @ (root) | 152.53.82.233 |
| A | gateway | 152.53.82.233 |
| A | vault | 152.53.82.233 |
| A | www | 152.53.82.233 |
| A | portainer | 152.53.82.233 |

Hostname on the box itself: system hostname `gateway`, FQDN `gateway.bryanwills.dev` — netcup's own SCP-assigned FQDN (`v220260840l004503315.goodsrv.de`) is irrelevant, don't try to change it there.

**Important:** verify MX records for bryanwills.dev (Google Workspace mail) survive the A-record change — they're separate records but confirm after cutover.

### 5d. infrapoc (work-adjacent NetBox/Nautobot server — separate from personal infra above, included here for the folder-structure precedent only)
- `/opt/stacks/nautobot/`, `/opt/stacks/netbox/` convention already proven here, being carried over to netcup
- Nightly config-backup pipeline: Oxidized (network devices, sourced from NetBox) + etckeeper (Pi `/etc`), pushed to Forgejo and mirrored to Azure DevOps

---

## 6. Immediate Priorities (as of 2026-09-07)

1. ~~MS-01 arrival + eGPU first power-on~~ — **done, working since 2026-09-08** (status was stale in this file until 2026-09-12 — see §5a-now for the correction). GPU confirmed working, a real "fallen off the bus" bug was root-caused and fixed, see `docs/infrastructure/eGPU/ai-nuc-egpu-buildlog.md`. This unblocks OpenJarvis, the Hermes tool-calling gap, AND the trading-bot signal service — one GPU serves all three, all still need to actually be built against it.
1a. **Trading bot: retire the freqtrade fork, start the Alpaca-adapter backend skeleton** — see `docs/trading/apexalgo-evaluation.md` for the full plan. ApexAlgo studied and rejected as a direct base (crypto/CCXT-only, no OSS license) but its architecture patterns (async engine, node-graph evaluator, risk nodes, event-driven bot console) are worth reimplementing clean-room against Alpaca first, then IBKR.
2. **OpenJarvis command-center v0 on that GPU** — morning brief from local sources, conversation-mode voice, HUD + product dashboards. Direction: `docs/infrastructure/openjarvis-command-center.md`. Do not start by cloning Peter Mach's chrome or greetings.
3. ~~Vaultwarden/Bitwarden fix~~ — **done**, see 5c. One loose end: extension logs in but vault data isn't loading yet — pick up when it hurts.
4. **Finish Buzz onboarding** — Bryan was mid-setup in the desktop app (identity import resolved via Keychain wipe; last screen was the agent-integration picker, Claude Code recommended). Confirm it actually completes and the workspace loads. Still open as of 2026-08-30 night. **As of 2026-09-12, Bryan is moving to work from the AI-NUC and mentioned continuing Buzz there** — unclear if that means resuming this same onboarding from the new machine or separate work; ask rather than assume, see §4f.
5. **Hashicorp Vault unseal** — migrated and data-verified, just needs Bryan to run `vault operator unseal` with his existing key shares when he's ready to use it.
6. ~~Hermes Agent + Gmail MCP reliability on netcup~~ — **substantially debugged**, see `docs/infrastructure/hermes-gmail-troubleshooting-2026-08-30.md`. Four real bugs found and fixed. Core finding still true on CPU: 8-9B local models are unreliable at tool-calling. GPU path above is the intended fix. Do not suggest Anthropic/OpenAI API keys. **As of 2026-09-12, Bryan mentioned setting up "the gmail mcp" on/from the AI-NUC** — unclear if this is the same Hermes-hosted integration above or new/separate work; ask rather than assume, see §4f.
7. ~~Gmail inbox backlog cleanup~~ — **done**, two deterministic (non-LLM) scripts: 2,037 Honey/SlickDeals emails trashed, 188 GitHub notifications marked read. See `docs/infrastructure/scripts/README.md`.
8. ~~**Little Creek reimage + k3s + Argo CD**~~ — **done 2026-10-03.** Node `littlecreek` is the control plane at `100.85.240.30`, Ubuntu 24.04.5. `https://argo.bryanwills.dev` terminates TLS on netcup and proxies to `100.85.240.30:8081`. Admin password changed. ai-nuc k3d `gitops` is stopped. Backup remains at `/opt/backups/littlecreek-final-2026-10-03` on netcup (63G).
9. ~~**Technical blog stood up on bryanwills.dev**~~ — **Ghost live 2026-09-17** at `https://blog.bryanwills.dev`. First-run admin: `/ghost`. SMTP not configured yet (empty `SMTP_PASS` in `/opt/stacks/ghost/.env`). Stack: `/opt/stacks/ghost/`.
10. ~~**Ghost / documentation-as-code site**~~ — **docs live 2026-09-17** at `https://docs.bryanwills.dev` (ProperDocs build served by nginx on netcup). Rebuild: `/opt/stacks/nginx/publish-docs.sh`. **Paperless-ngx running 2026-09-17** on ai-nuc, Tailscale only: `http://ai-nuc.taild5c0d3.ts.net:8010` (Honcho keeps `:8000`). Consume: `/opt/stacks/paperless/consume`. Admin creds in `/opt/stacks/paperless/.env`. Gateway SSH user is `bryanwills`, not `bryan`.
11. **Student loan deferment** — needs to go back into deferment before the 90/120-day mark (60-day mark hit Aug 30, 2026); exploring having someone else make the call due to anxiety, possibly via a signed waiver.
12. **Credit report / financial** — evaluating whether to resume Norcross Consulting ($109/mo credit repair) or handle differently now that mental-health-related accommodations may apply; looking for a financial advisor experienced with neurodivergent clients (investments, LLC/business finances, CPA help, eventual return to active day trading).
13. **Local ND community** — Bryan is making more contacts locally. Keep the product honest enough to show them; do not oversell a HUD that does not run yet.
14. ~~**Honcho on the NUC + Mac pointer**~~ — **running 2026-09-13.** NUC API healthy. Mac uses `~/.config/.honcho/config.json` (dotfiles) plus `~/.honcho` symlink. OpenWebUI Traefik template still not applied. Next NUC stack work: migrate OpenWebUI to `/opt/stacks/open-webui` and turn on tools/PDF/MCP.
16. ~~**Ollama HTTPS last mile**~~ — **done 2026-09-19.** Cert live. Browser `/` = `unauthorized` is the bearer gate, not a broken cert. Clients: `https://ollama.bryanwills.org/v1` + key in `/opt/stacks/ollama-gateway/.env`. No home WAN port-forward.
17. **Graylog / central syslog (soon)** — not on netcup. littlecreek used to run `graylog-server` + `rsyslog-server`. AT&T BGW syslog page is **Off**. Do not point that page at the public netcup IP on UDP 514 (cleartext across the WAN). After 8311 / or on the tailnet, stand Graylog up as `/opt/stacks/graylog`. Do not factory-reset the BGW to clean duplicate `ai-nuc` DHCP names.
15. **AI-NUC file transfer + local RAG ingest** — ~~done~~ 2026-09-12, see §4f and `docs/infrastructure/ai-nuc-smb-mount.md`. Nothing further needed unless it breaks or the embed hook needs to move to a heavier store.

---

## 7. Open Decisions (do not assume these are settled)

- LLC legal name — unresolved, many names rejected
- How Hermes (netcup 24/7 gateway) and the OpenJarvis fork share memory, voice, and channels. Do not silently retire Hermes.
- ~~Mini-PC after the eGPU bridge (MS-01 vs MS-02)~~ — **resolved 2026-09-07: MS-01** purchased, delivery pending
- Trading bot repo name/location (replacing the freqtrade fork), and where IB Gateway/TWS runs long-term given the NUC will physically travel between home and work — see `docs/trading/apexalgo-evaluation.md` §6
- Whether Norcross Consulting services are still needed
- Exact scope/timeline for the "someone else handles the deferment call" plan
- Server EOL audit toolkit, homepage dashboard recurring blank-grid issue, WSL2 environment — tracked in their own areas, not detailed here to keep this file lean
- **One** coding-agent board later: Multica **or** Beads **or** Vibe Kanban. Do not run all three. Default lean: Multica (Bryan asked 2026-09-19) as the Jira-shaped layer; Beads only if he wants a git-local graph instead of a UI.

---

## 8. Later tooling (from the “40 things to install in Claude” list + extras)

**Not standing any of this up now.** Hermes stays the gateway. Honcho stays Hermes memory. Buzz stays product channels. Open WebUI + Ollama stay the local chat desk. Karpathy did not build Multica.

### Do later (fits the LLC / office-plan work)

| Item | Why it fits | Where it would live |
|---|---|---|
| **Multica** (`multica-ai/multica`) | Jira-shaped board: assign MealForge / LinguaBridge / OpenJarvis / trading issues to Cursor or Claude Code, review diffs. **Not a Buzz replacement.** | Container later, Mac or NUC daemon, `/opt/stacks/multica` if on the NUC |
| **Beads** (`bd`) | Already flagged in §4e. Git-local task graph for agents. Pick this **or** Multica, not both as “the board.” | CLI on Mac; optional in product repos |
| **Context7** | Current library docs while coding Next/Supabase/LiveKit (LinguaBridge, MealForge) | Cursor MCP (may already be available via plugins) |
| **Playwright MCP** | Click-test the web apps the way a user would (user rule already wants this) | Mac; later CI |
| **Firecrawl** | Blog, recipe/docs ingest, competitor pages. **Already in Cursor plugins** — do not install a second copy | Keep the existing MCP |
| **Repomix** | Pack a repo for the local 27B / LVS rewrite when GitHub Enterprise tokens are tight | Mac CLI, ad hoc |
| **Karpathy-inspired skills** | Four rules (think, simple, surgical, tests). Cheap Cursor rule, not a stack | `.cursor/rules` if Bryan wants it |
| **ui-ux-pro-max / addyosmani-skills / taste-skill** | MealForge + LinguaBridge UI quality | Skills on the Mac when those apps are in active UI work |
| **Headroom / Caveman** | Shrink tool output / replies. Helps the **work token-cap** problem and local `num_ctx` | Evaluate for the LVS presentation path, not for customer-data apps |
| **Serena** | LSP jump-to-symbol on a huge LVS / office-plan tree | Only if the repo is too big for grep |
| **GitHub MCP** | Claude Code talking to issues/PRs. `gh` already covers Bryan on the CLI | Only if Claude Code at work needs it |
| **Pin Open WebUI Drive `setParent` to the Ring folder** | Easier nav for the property/camera exercise | NUC picker patch, when he asks |
| **`owui-tunnel` LaunchAgent** | `start` / `stop` for `localhost:3000` without a leftover Terminal. Drive OAuth still needs this. Daily chat can stay on Tailscale. | Mac: `scripts/macbook/owui-tunnel.sh` → `~/bin/owui-tunnel` |
| **Mac file inventory (read-only)** | Size/count map before any tidy. Safe during Time Machine. Upload to Open WebUI Knowledge. | `scripts/macbook/mac-file-inventory.sh` |
| **Hermes filesystem / terminal on the Mac** | The only agent that should `mv` Mac files. Open WebUI tools see the NUC disk. | Already on the laptop; new session per folder |
| **Open WebUI Knowledge (Claude/ChatGPT export)** | Hygiene context: “what did I tell Claude about these folders.” ChatGPT zip imports; Claude zip does not auto-convert. | NUC Open WebUI Workspace → Knowledge |
| **Open WebUI Data Controls → Import Chats** | Optional sidebar history after a Claude→OWUI converter. Re-import duplicates. | Only after Knowledge is done |
| **Paperless** | Archive PDFs *after* you pick keepers | Already on Tailscale `:8010` |

### Skip or already owned (do not stack)

| Item | Why skip |
|---|---|
| claude-mem, agentmemory, graphify/codegraph as a second brain | **Honcho** owns Hermes memory. **PROJECT_STATE** owns cross-tool continuity. A second injector = split brain |
| Vibe Kanban, Archon, gstack, oh-my-claudecode, ECCC | Same job as Multica / Cursor / existing planner. One spine |
| learn-claude-code | Tutorial. Bryan already runs agents |
| cc-switch, claude-code-router | Routing is already `https://ollama.bryanwills.org/v1` + Cursor/Hermes. Don’t add another router yet |
| Official Anthropic skills dump, awesome-*-lists, system-prompts packs | Catalogs, not installs. Browse when a job exists |
| Claude huddle, Codex-as-Claude-plugin | Extra Claude Code chrome. Not the LLC bottleneck |
| OpenClaw anything | Standing rule: Hermes, not OpenClaw |
| Open WebUI filesystem MCP → Mac `$HOME` | Open WebUI is on the NUC. That path would expose the laptop disk to the container. Hermes-on-Mac only |

### Also later (not on that list, still useful)

- **Graylog** — already §6 item 17
- **Open WebUI Knowledge** ingest of Claude/ChatGPT exports (not Honcho unless we build a sync). Process: `docs/infrastructure/mac-file-hygiene.md`. Wait for Time Machine to finish before any moves.
- **Do not** add an Open WebUI filesystem MCP pointed at Mac `$HOME`. That would mount the laptop onto the NUC.
- **LVS / Jammy token presentation** — weekend: local NUC as default, Enterprise tokens as overflow
- **SearXNG** — already on the NUC; use per-chat, off for Ring/customer data
- **Paperless** — already on Tailscale `:8010` for on-prem docs
- **Drive picker “My Drive root only”** — optional after Ring `setParent`
- **Capture spine** — one inbox, Obsidian as the only human vault, Honcho for Hermes facts, n8n later for Plaud. Doc: `docs/infrastructure/capture-and-build-spine.md`
- **Grok as a Hermes provider** — later, via official xAI OAuth. Not a second gateway. Not this week.
