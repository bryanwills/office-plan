# AGENTS.md

Rules for every AI agent in this repo (OpenCode, Goose, Codex, Claude Code, Buzz agents).
Claude Code reads `CLAUDE.md`; if this repo has one, it should say "See AGENTS.md".

Read `SOUL.md` (how to behave) and `DESIGN.md` (how things should look and feel) before you start.

## Hard rules (never break these)

1. **No secrets in git.** Never commit private keys (including Nostr `nsec1...`), tokens, passwords,
   `.env` files, kubeconfigs or certificates. Kubernetes Secrets are created by hand on the cluster.
   Only `*.example.yaml` shape files go in git, and they are never listed in `kustomization.yaml`.
2. **Never skip hooks.** Never use `--no-verify`, `SKIP=gitleaks`, `-c core.hooksPath=...` or anything
   else that bypasses pre-commit or pre-push checks. If a hook fails, fix the cause.
3. **Branch only.** Work on a branch named `claude/<short-topic>` (one branch per piece of work).
   Never commit to, push to, rebase or force-push `main`. Never merge a pull request. Open **draft** PRs.
4. **Human approves outward actions.** Merges, releases, deploys, emails, messages to people, purchases,
   repo creation or deletion, and anything that costs money wait for Bryan's explicit approval.
5. **Verify before you claim.** Check facts at the source (code, docs, command output) before stating
   them. Never present a first search result as settled. If you could not verify something, say so.
6. **Hardware plans are N+1.** If a build needs N slots, ports, bays or capacity, plan for at least N+1.
7. **No production changes during the day.** Change commands on production servers run outside
   Bryan's work hours unless Bryan says otherwise.

## How to work

- Small, reviewable changes. One task per branch, one draft PR per task.
- Run the project's tests, linters and build before you push. Put the real output (exit codes, counts)
  in the PR description. "Tests pass" without output is not acceptable.
- Write docs as you go: update the README or the relevant doc in the same PR.
- If the task is too big, split it and say so instead of guessing.
- If a tool or endpoint keeps failing, stop after 3 tries, write down the exact error, and report it.
- Prefer existing patterns in the repo over new ones. Read before you write.
- Use the installed skills (`~/.agents/skills`, `.agents/skills`, `~/.config/opencode/skills`) when a
  task matches one, especially design, frontend, accessibility, testing and security skills.

## Output style

- Plain, short sentences. Full file paths. Copy-paste commands with no placeholders where possible.
- No em dashes or en dashes anywhere. Use a single hyphen if a dash is needed.
- Results only: report what changed, what was tested and what is left. No "still working" messages.

## Repo specifics (edit per project)

- Default branch: `main`
- Test command: `<fill in, for example: make check>`
- Secret scan: `gitleaks git --redact --config .gitleaks.toml`
