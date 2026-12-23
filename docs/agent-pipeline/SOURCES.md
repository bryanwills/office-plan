# Source register

Outside facts the build plan rests on. Read on 2026-12-22 and 2026-12-23 unless noted.

| # | Source | What it supports |
|---|---|---|
| 1 | [block/buzz](https://github.com/block/buzz), commit `bd8eacf` (2026-12-22): `Cargo.toml` workspace members, `crates/buzz-cli/src/lib.rs`, `crates/buzz-cli/src/commands/event_output.rs`, `crates/buzz-admin/src/main.rs` | `buzz-acp` and `buzz-agent` are no longer workspace crates. `buzz messages send` takes `--channel`, `--content -` (stdin), `--reply-to`; `buzz messages get` takes `--since` and global `--format agent` (fields `id`, `pubkey`, `content`, `created_at`, `tags`). Env `BUZZ_PRIVATE_KEY`, `BUZZ_RELAY_URL`, `BUZZ_AUTH_TAG`. `buzz-admin generate-key` prints `Public key:` and `Secret key:` lines; `add-member --pubkey <hex> [--role]`. `buzz users get` with no pubkey returns your own profile. CLI `agents draft-create` is removed. |
| 2 | [block/buzz docs/remote-agents.md](https://github.com/block/buzz/blob/main/docs/remote-agents.md) | The Kubernetes provider binding and its image were removed. Any launcher that sets a keypair and relay URL is valid. |
| 3 | [block/buzz crates/buzz-persona/PERSONA_PACK_SPEC.md](https://github.com/block/buzz/blob/main/crates/buzz-persona/PERSONA_PACK_SPEC.md) | `.agents/skills/<name>/SKILL.md` is the canonical skill location in the Buzz ecosystem. |
| 4 | [block/buzz-app README](https://github.com/block/buzz-app) (stored copy 2026-12-14) | Desktop app harnesses: Claude, Codex, Goose, Pi. "Agents run on your computer while Buzz is open." No OpenCode, no headless server mode documented. |
| 5 | [OpenCode skills](https://opencode.ai/docs/skills/) | Global skills from `~/.config/opencode/skills`, plus `~/.claude/skills` and `~/.agents/skills`; project `.opencode/skills`, `.claude/skills`, `.agents/skills`; `SKILL.md` needs `description`; `skill` permission. |
| 6 | [OpenCode permissions](https://opencode.ai/docs/permissions/) | V2 `permissions` array of `{action, resource, effect}`; last match wins; unmatched means ask; `shell` replaces `bash`. |
| 7 | [OpenCode providers](https://opencode.ai/docs/providers/) | Ollama provider with `settings.baseURL` ending in `/v1`; `apiKey` optional; `{env:VAR}` substitution. |
| 8 | [OpenCode agents](https://opencode.ai/docs/agents/) | Markdown agents in `~/.config/opencode/agents/` or `.opencode/agents/`; `mode: subagent`; per-agent `permissions`; `subagent` tool. |
| 9 | [OpenCode CLI commands](https://opencode.ai/docs/cli/commands/) | `opencode run --model --agent --format json --auto --archived`; `opencode serve --hostname --port`. |
| 10 | [OpenCode rules](https://opencode.ai/docs/rules/) | `AGENTS.md` from the workspace up and `~/.config/opencode/AGENTS.md`; `instructions` array for extra files such as SOUL.md and DESIGN.md. |
| 11 | [OpenCode migrate from V1](https://opencode.ai/docs/migrate-v1/) | `provider` to `providers`, `permission` to `permissions`, `bash` to `shell`, `task` to `subagent`; V2 still reads V1 config. |
| 12 | [vercel-labs/skills README](https://raw.githubusercontent.com/vercel-labs/skills/HEAD/README.md) | `npx skills add`, `list`, `-g` for user-wide installs; `skills-lock.json`; project installs to `.agents/skills/<name>`. |
| 13 | [skills CLI options](https://www.mintlify.com/vercel-labs/skills/api/cli-options) | `skills experimental_install` restores from `skills-lock.json`; `-y` for unattended installs. |
| 14 | [Ollama context length](https://docs.ollama.com/context-length) | Default context by VRAM (24 to 48 GiB gets 32k); agents and coding tools need at least 64000; check with `ollama ps`. |
| 15 | [Ollama FAQ](https://docs.ollama.com/faq) | Memory scales with `OLLAMA_NUM_PARALLEL` * `OLLAMA_CONTEXT_LENGTH`; queued requests are processed in order; `OLLAMA_NUM_PARALLEL` (default 1), `OLLAMA_MAX_LOADED_MODELS`, `OLLAMA_MAX_QUEUE`, `OLLAMA_FLASH_ATTENTION`, `OLLAMA_KV_CACHE_TYPE` (`q8_0`), set with `systemctl edit ollama.service`. |
| 16 | [OpenCode issue 25352](https://github.com/anomalyco/opencode/issues/25352) (stored copy 2026-09-27) | Small local models (qwen3.5 9B and 4B) stall on tool calls in OpenCode. Supports using the 27B for real work. |
| 17 | [Kubernetes Jobs](https://kubernetes.io/docs/concepts/workloads/controllers/job/) | `suspend`, `backoffLimit`, `activeDeadlineSeconds` (wins over backoffLimit), `ttlSecondsAfterFinished`. |
| 18 | [Kubernetes CronJobs](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/) | Considered for scheduling (has `timeZone`); not used, because the chief needs queue state anyway. |
| 19 | [coder/envbuilder](https://github.com/coder/envbuilder) | Builds devcontainers in Kubernetes with Kaniko and does destructive filesystem operations; considered and not chosen for workers. |
| 20 | [devcontainers/ci](https://github.com/devcontainers/ci) | `devcontainers/ci@v0.3` with `imageName`, `cacheFrom`, `push: always` prebuilds devcontainer images in CI. |
| 21 | [GitHub: installation access tokens](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app) | App JWT to `POST /app/installations/{id}/access_tokens`, can narrow to listed repositories and permissions, tokens expire after one hour. |
| 22 | [MCP Python SDK: running your server](https://py.sdk.modelcontextprotocol.io/run/) | Streamable HTTP transport, default endpoint `/mcp`. The newest SDK renames FastMCP to `MCPServer`, which is why the bridge pins `mcp<2`. |
| 23 | [gitleaks](https://github.com/gitleaks/gitleaks) and [v8.28.0 release mirror](https://www.sourceforge.net/projects/gitleaks.mirror/files/v8.28.0) | gitleaks v8 `git` and `dir` subcommands; v8.28.0 exists. Check for a newer tag before pinning. |
| 24 | [devtoolsdaily: a week with Buzz coding agents](https://www.devtoolsdaily.com/blog/a-week-with-buzz-coding-agents/) (read in an earlier session on 2026-11-22, not re-read today) | Containers capped at about 1 core and 1 GB were OOM-killed during builds; agents posted "still working" while never pushing. Supports 4 Gi job limits and results-only reporting. |

## Internal sources (Bryan's own repos and files)

- `office-plan` main at `a57ed34`: `images/buzz-agent-runner/*`, `gitops/buzz-agents/*`, `gitops/coder-workspaces/*`,
  `docs/infrastructure/stacks/buzz/{AGENT-SWARM-PLAN,implementation_plan,SETUP}.md`, `docs/pipeline/*`,
  `docs/infrastructure/searxng-ai-nuc.md` (SearXNG on `100.73.71.29:8888`).
- `office-plan` branch `claude/nostr-key-rotation`: `docs/security/nostr-key-rotation/guide.md` (gitleaks Nostr rule,
  hooks must run in every agent environment, CI scan).
- `bryanwills/NexusAssistant` and `bryanwills/mealforge` on GitHub (2026-12-23): branch lists, top-level files,
  mealforge `package.json` (pnpm 10, node >=24, husky, turbo) and `.nvmrc` (24).
- Nexus Jobs MVP (project files `nexus-jobs/`): `job-image/Dockerfile`, `job-image/nexus-job.sh`,
  `router/ollama-override.conf`, `DESIGN.md`. The worker script here is adapted from `nexus-job.sh`.
