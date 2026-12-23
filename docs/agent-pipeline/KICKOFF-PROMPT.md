# OpenCode kickoff prompt

Paste the block below into OpenCode on the MacBook Pro, started in `~/code/office-plan` (fresh clone, see
BUILD-PLAN.md Phase 0). Use your strongest local model. Run one phase per session if the context fills up;
start the next session with the same prompt and "Continue with Phase N".

```text
You are building the Nexus idea-to-agents pipeline described in docs/agent-pipeline/.

Read these first, in order, and follow them exactly:
1. docs/agent-pipeline/BUILD-PLAN.agent.md   (the spec, rules, facts, decisions, phases)
2. docs/agent-pipeline/BUILD-PLAN.md         (full commands and verification per phase)
3. docs/agent-pipeline/templates/AGENTS.md, SOUL.md, DESIGN.md
4. The files under docs/agent-pipeline/reference/ that the current phase copies.

How to work:
- Start with Phase 0 unless I say "Continue with Phase N". Do exactly one phase, then stop.
- Make a branch claude/agent-pipeline-pN-<topic> from origin/main. Copy the reference files to the paths
  the phase names. Change only what the phase says.
- Before you rely on any command, flag or config key, check it (--help, the tool's docs, or the source)
  and fix the plan if it is wrong. Note every correction in the PR description.
- Run the phase's checks that are safe on this Mac (lint, tests, test_chief.py, gitleaks, yaml parsing).
- Commands for ai-nuc, littlecreek or netcup: do not run them. Print them in a fenced block for me to run,
  with the host named above each block, and tell me what output to expect.
- Commit with a clear message, push the branch, open a DRAFT PR with: what changed, checks run with real
  output, commands for me to run, and anything you could not verify.
- Never touch main, never merge, never force-push, never use --no-verify, never write a secret to any file.
- Use the installed skills when they fit (ls ~/.agents/skills ~/.config/opencode/skills).
- No em dashes or en dashes anywhere. Keep messages short: result first, then what I need to do.
- If something blocks you three times, stop and tell me the exact error.

When the phase is done, reply with: PR link, the commands I must run (by host), and the one question you
need answered before the next phase, if any.
```
