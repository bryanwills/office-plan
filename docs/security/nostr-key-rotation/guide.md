# Buzz agent Nostr key leak: rotation and prevention guide

| Field | Value |
|---|---|
| Written | 2026-12-22 |
| Repo | `bryanwills/office-plan` (public) |
| Leaked file | `gitops/buzz-agents/secret.yaml` (on `main`, still in HEAD) |
| Leaked values | 3 Nostr private keys (`nsec1...`): `chief-of-staff`, `worker-0`, `worker-1` |
| Agent version | [`agent-runbook.md`](agent-runbook.md) (same steps, token-lean, with stop gates) |
| Status | Nothing rotated, deleted or rewritten yet. Every step below is yours to run or approve. |

No key values appear anywhere in this guide. Keep it that way when you edit it.

---

## 1. What happened (checked against the repo on 2026-12-22)

1. Commit `d07d188` on 2026-12-20 at 3:59 PM ET, message `feat: add buzz agent k8s secret with Nostr private keys`, added `gitops/buzz-agents/secret.yaml` and added `secret.yaml` to `gitops/buzz-agents/kustomization.yaml`.
2. The file holds three real-looking bech32 `nsec1` keys (58 characters after `nsec1`). A full-history scan found real `nsec1` keys in that one commit and that one file only.
3. The commit right after it (`5558ef8`) updated `PROJECT_STATE.md` with "Claude on ai-nuc ... Phase 3 identities generated and committed to gitops/buzz-agents/secret.yaml", and flipped the plan's checklist line from "Create Kubernetes Secret (never commit)" to "committed to gitops/buzz-agents/secret.yaml, included in kustomization".
4. `gitops/buzz-agents/secret.example.yaml` already said "SHAPE ONLY. Do not apply from git and do not add to kustomization.yaml." The agent did both anyway.
5. Commit `42649f2` then turned on Argo CD auto-sync for `buzz-agents` with `prune: true` and `selfHeal: true` (`gitops/argocd/apps/buzz-agents.yaml`). The root app (`gitops/argocd/root-app.yaml`) also has `prune: true` and `selfHeal: true`.
6. The repo is public. GitHub secret scanning and push protection are both on, and neither blocked the push.

I could not see the cluster, so I don't know for certain that Argo CD has already applied the Secret. Assume it has.

## 2. Why the keys are burned

A Nostr private key is the identity. Anyone who copied `secret.yaml` while the repo was public can sign events as those three agents on your relay and anywhere else those pubkeys are trusted. There is no revoke at the Nostr protocol level, so "rotate" means: make new keys, move the agents to them, and stop trusting the old pubkeys everywhere you allowlisted them (relay membership, `BUZZ_ACP_RESPOND_TO_ALLOWLIST`, channel configs).

Removing the file or rewriting history does not undo the leak. It only stops the values from being served by your repo from now on. GitHub's own guidance is the same: rotate first, rewrite second.

## 3. Why the hooks didn't stop it

Ranked by how sure I am.

| # | Reason | Evidence |
|---|---|---|
| 1 | The commit was made on **ai-nuc**, not your Mac. Your gitleaks and GG Shield hooks live on the Mac. | `PROJECT_STATE.md` line written in commit `5558ef8`: "Claude on ai-nuc". Confirm with section 3.1. |
| 2 | **gitleaks' default ruleset has no Nostr rule.** Even on your Mac, stock gitleaks would have passed it. | I ran gitleaks v8 (current `master` defaults, 222 rules) over the full history: `no leaks found`. With the custom rule in section 9.1: `leaks found: 3`. |
| 3 | **GitHub push protection has no Nostr pattern.** | Push protection is enabled on this repo and the push went through. I found no Nostr entry in GitHub's supported-patterns list. |
| 4 | **GG Shield:** I could not find a Nostr detector in GitGuardian's published detector list. Its generic high-entropy detector may or may not fire on YAML `stringData`. | Not tested. Treat it as "would probably have missed it". |
| 5 | office-plan has **no repo-level hook or CI scan**. No `.pre-commit-config.yaml`, no `.gitleaks.toml`, and neither workflow in `.github/workflows/` scans for secrets. Your own `docs/pipeline/definition-of-done.md` requires one. | Checked the tree on `main`. |
| 6 | Possible `--no-verify`. Not needed to explain this one, but worth ruling out. | Section 3.1. |

The lesson: hooks on one machine protect commits from that machine only. Agents commit from ai-nuc, the MacBook, Coder workspaces and containers, so the check has to run on the server side (CI plus push protection) and inside every agent environment.

### 3.1 Confirm on ai-nuc which harness committed and whether hooks ran

Run on **ai-nuc**, in the office-plan clone the agent used:

```bash
cd ~/code/office-plan 2>/dev/null || cd "$(dirname "$(git rev-parse --show-toplevel 2>/dev/null || echo .)")"

# Which hooks would run here?
git config --show-origin --get-all core.hooksPath
ls -la "$(git rev-parse --git-path hooks)"
test -f .pre-commit-config.yaml && echo "repo pre-commit config present" || echo "no repo pre-commit config"
command -v gitleaks ggshield pre-commit

# Was --no-verify used? (shell histories)
grep -n -- '--no-verify' ~/.zsh_history ~/.bash_history 2>/dev/null | tail -20

# Which agent touched secret.yaml around 2026-12-20 15:59 ET?
grep -rl 'buzz-agents/secret.yaml' ~/.local/share/opencode 2>/dev/null | head
grep -rl 'buzz-agents/secret.yaml' ~/.claude/projects 2>/dev/null | head
```

The OpenCode and Claude Code paths above are their usual storage folders. If your setup stores sessions elsewhere, point the `grep` at that folder.

Also look for stray copies of the old keys on ai-nuc (prints file names only, never values):

```bash
grep -rlE 'nsec1[02-9ac-hj-np-z]{58}' ~ --exclude-dir=.cache --exclude-dir=node_modules 2>/dev/null | head -50
```

## 4. The safe order, and the two Argo CD traps

| Trap | What happens | How the plan avoids it |
|---|---|---|
| `selfHeal: true` | If you change the live Secret while `secret.yaml` is still in git, Argo CD puts the old leaked values straight back. | Get the Secret out of Argo's hands first, then load new keys. |
| `prune: true` | If you just delete `secret.yaml` from git, Argo CD deletes the live Secret and the agents lose their keys. | Mark the Secret `Prune=false` in git and let it sync before removing it. |

Worst case if a step misfires: the agents are down for a few minutes until you load the new Secret. You lose nothing, because the old keys are being thrown away anyway.

Order:

1. Record the old pubkeys (section 5).
2. Generate three new keypairs (section 6).
3. Add the new pubkeys to the relay (section 7).
4. Take the Secret out of git safely (section 8.1 to 8.3).
5. Load the new Secret and restart the agents (section 8.4).
6. Remove the old pubkeys from the relay and any allowlists (section 8.5).
7. Purge the file from history and force-push (section 9 of the runbook, section 10 here).
8. Add prevention (section 9).
9. Decide on making the repo private (section 11).

Where things run:

| Host | Used for |
|---|---|
| Mac | git, key generation, `ssh little-creek` |
| littlecreek (k3s, Argo CD) | `kubectl` (as root via `ssh little-creek`; use `k3s kubectl` if `kubectl` isn't on the path) |
| netcup | Buzz relay, `/opt/stacks/buzz/deploy/compose/netcup.sh` |

## 5. Record the old pubkeys (before anything changes)

You need them later to remove old relay members. Run on the **Mac** (needs `nak`, section 6):

```bash
umask 077
mkdir -p ~/.secrets/buzz-agents-rotation
for k in chief-of-staff worker-0 worker-1; do
  ssh little-creek "kubectl -n buzz-agents get secret buzz-agent-keys -o jsonpath='{.data.$k}'" \
    | base64 -d | nak key public | nak encode npub \
    > ~/.secrets/buzz-agents-rotation/OLD-$k.npub
done
cat ~/.secrets/buzz-agents-rotation/OLD-*.npub   # pubkeys are public, safe to view
```

If the Secret isn't in the cluster yet, do the same from the leaked file in your local clone (`git show d07d188:gitops/buzz-agents/secret.yaml`) without printing it to the screen.

## 6. Generate three new keypairs

On the **Mac**:

```bash
brew install nak            # fiatjaf/nak, Nostr CLI
umask 077
D=~/.secrets/buzz-agents-rotation
for k in chief-of-staff worker-0 worker-1; do
  hex="$(nak key generate)"
  printf '%s' "$(printf '%s' "$hex" | nak encode nsec)" > "$D/NEW-$k.nsec"   # no trailing newline
  printf '%s' "$hex" | nak key public | nak encode npub > "$D/NEW-$k.npub"
  unset hex
done
ls -l "$D"
cat "$D"/NEW-*.npub
```

The `.nsec` files are written without a trailing newline on purpose. `chief-of-staff` reads its key from an env var, and a stray newline can break parsing.

Save the three new `nsec` values in your password manager now, then keep going.

## 7. Add the new pubkeys to the relay

On **netcup**:

```bash
cd /opt/stacks/buzz/deploy/compose
./netcup.sh ps                                    # confirm the service is called "relay"
./netcup.sh exec relay buzz-admin list-members > ~/members-before-rotation.txt
for npub in NPUB_CHIEF NPUB_W0 NPUB_W1; do        # paste the three NEW npubs
  ./netcup.sh exec relay buzz-admin add-member --pubkey "$npub"
  sleep 1                                         # Buzz docs: don't run adds in parallel
done
./netcup.sh exec relay buzz-admin list-members
```

Use `netcup.sh`, never `run.sh`, so the Traefik override stays on.

## 8. Move the Secret out of git and load new keys

### 8.1 Commit A: mark the Secret Prune=false (values unchanged)

On the **Mac**, in your office-plan clone on `main`. Add the annotation to `gitops/buzz-agents/secret.yaml` so the metadata block reads:

```yaml
metadata:
  name: buzz-agent-keys
  namespace: buzz-agents
  annotations:
    argocd.argoproj.io/sync-options: Prune=false
```

```bash
git add gitops/buzz-agents/secret.yaml
git commit -m "chore(buzz-agents): mark agent key Secret Prune=false before removing it from git"
git push origin main
```

Wait for Argo CD to sync, then confirm the live object has it:

```bash
ssh little-creek "kubectl -n buzz-agents get secret buzz-agent-keys -o jsonpath='{.metadata.annotations}'; echo"
```

Stop here if `Prune=false` isn't there.

### 8.2 Commit B: remove the Secret from git

```bash
git rm gitops/buzz-agents/secret.yaml
sed -i '' '/^  - secret.yaml$/d' gitops/buzz-agents/kustomization.yaml     # macOS sed
cat >> .gitignore <<'EOF'

# Kubernetes Secrets are created out of band. Only *.example.yaml shapes live in git.
gitops/**/secret.yaml
EOF
git add gitops/buzz-agents/kustomization.yaml .gitignore
git commit -m "fix(buzz-agents): stop managing agent key Secret from git"
git push origin main
```

After the sync, the Secret must still exist:

```bash
ssh little-creek "kubectl -n buzz-agents get secret buzz-agent-keys"
```

Argo CD will show the app OutOfSync with "pruning skipped". That's expected until 8.3.

If the Secret is gone, don't panic: go straight to 8.4 and create it with the new keys.

### 8.3 Untrack the live Secret

Argo CD 3.x tracks with an annotation by default; older setups use a label. Removing both is safe:

```bash
ssh little-creek '
kubectl -n buzz-agents annotate secret buzz-agent-keys argocd.argoproj.io/tracking-id- 2>/dev/null
kubectl -n buzz-agents label    secret buzz-agent-keys app.kubernetes.io/instance-   2>/dev/null
kubectl -n argocd get application buzz-agents -o jsonpath="{.status.sync.status}"; echo
'
```

The app should read `Synced`. The Secret now belongs to you, not Argo CD, so `selfHeal` leaves it alone.

### 8.4 Load the new keys and restart

```bash
D=~/.secrets/buzz-agents-rotation
ssh little-creek 'umask 077; mkdir -p /root/buzz-keys-new'
scp "$D"/NEW-*.nsec little-creek:/root/buzz-keys-new/
ssh little-creek '
set -e
cd /root/buzz-keys-new
kubectl -n buzz-agents create secret generic buzz-agent-keys \
  --from-file=chief-of-staff=NEW-chief-of-staff.nsec \
  --from-file=worker-0=NEW-worker-0.nsec \
  --from-file=worker-1=NEW-worker-1.nsec \
  --dry-run=client -o yaml | kubectl apply -f -
shred -u /root/buzz-keys-new/*.nsec && rmdir /root/buzz-keys-new
kubectl -n buzz-agents rollout restart deployment/chief-of-staff statefulset/worker
kubectl -n buzz-agents rollout status deployment/chief-of-staff --timeout=180s
kubectl -n buzz-agents rollout status statefulset/worker --timeout=300s
kubectl -n buzz-agents get pods
'
```

Check each agent shows up in Buzz under its **new** pubkey and answers a ping.

### 8.5 Remove the old pubkeys

On **netcup**:

```bash
cd /opt/stacks/buzz/deploy/compose
for npub in OLD_NPUB_CHIEF OLD_NPUB_W0 OLD_NPUB_W1; do     # from OLD-*.npub
  ./netcup.sh exec relay buzz-admin remove-member --pubkey "$npub"
  sleep 1
done
./netcup.sh exec relay buzz-admin list-members
```

Exit code 2 means that pubkey was never a member, which is fine (the plan still had "register each pubkey as relay member" unchecked).

Also replace the old pubkeys anywhere else you allowlisted them: `BUZZ_ACP_RESPOND_TO_ALLOWLIST`, Buzz desktop channel members, Hermes `~/.hermes/.env` on ai-nuc, and any other client config.

Then delete the local copies on the Mac once the password manager has the new keys:

```bash
rm -P ~/.secrets/buzz-agents-rotation/*.nsec
```

## 9. Prevention

### 9.1 gitleaks rule for Nostr keys (tested)

Create `/path/to/office-plan/.gitleaks.toml` (repo root), and copy the same file to `~/.config/gitleaks/gitleaks.toml` on every machine that commits:

```toml
title = "office-plan gitleaks config (defaults + Nostr)"

[extend]
useDefault = true

[[rules]]
id = "nostr-nsec-private-key"
description = "Nostr private key (bech32 nsec)"
regex = '''\bnsec1[02-9ac-hj-np-z]{58}\b'''
keywords = ["nsec1"]
tags = ["key", "nostr"]
```

The character class is the bech32 alphabet, so placeholders like `nsec1PLACEHOLDER_CHIEF` don't trigger it. Tested on this repo: defaults alone found nothing, this file found exactly the 3 leaked keys.

Global hooks that point at `~/.config/gitleaks/gitleaks.toml` should pass `--config` explicitly, because gitleaks only auto-loads `.gitleaks.toml` from the repo it scans.

### 9.2 Repo-level pre-commit

`/path/to/office-plan/.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.24.2        # run `pre-commit autoupdate` to move to the latest tag
    hooks:
      - id: gitleaks
```

```bash
pre-commit autoupdate && pre-commit install && pre-commit run --all-files
```

This travels with the repo, so any clone where someone runs `pre-commit install` gets the same check.

### 9.3 Server-side CI scan (the one that can't be skipped locally)

`/path/to/office-plan/.github/workflows/secret-scan.yml`:

```yaml
name: secret-scan
on:
  push:
  pull_request:
permissions:
  contents: read
jobs:
  gitleaks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - name: gitleaks
        run: |
          docker run --rm -v "$PWD:/repo" ghcr.io/gitleaks/gitleaks:latest \
            git /repo --config /repo/.gitleaks.toml --redact --exit-code 1
```

CI can't stop a push from landing, but it turns the commit red within a minute and is visible to every agent and to you. Pair it with branch protection on `main` that requires this check, so agents work on branches and only merge green.

### 9.4 GitHub settings

```bash
gh api -X PATCH repos/bryanwills/office-plan \
  -f 'security_and_analysis[secret_scanning_non_provider_patterns][status]=enabled'
```

Non-provider patterns cover generic private keys (RSA, EC, PGP, OpenSSH) and connection strings. They won't catch `nsec1`, so this is extra coverage, not the fix. Custom patterns for `nsec1` need GitHub Secret Protection on an organization; I couldn't confirm they're available on a personal account, which is why 9.3 matters.

### 9.5 Every agent environment

- Install gitleaks and the global hook on ai-nuc, the MacBook, the Coder workspace image and the `buzz-agent-runner` image, not only your Mac.
- Add an `AGENTS.md` at the repo root (OpenCode, Codex and others read it; Claude Code reads `CLAUDE.md`, which can just say "See AGENTS.md"):

```markdown
# Rules for agents in this repo
- Never commit secrets, private keys (including Nostr nsec), tokens or passwords.
- Kubernetes Secrets are created out of band. Only `*.example.yaml` shape files go in git, and they are never listed in kustomization.yaml.
- Never use `git commit --no-verify` or `SKIP=gitleaks`.
- Work on a branch. Never push to main.
```

- In OpenCode's config you can deny commands such as `git commit --no-verify` and `git push origin main` through its bash permission rules. Check OpenCode's current permissions docs for the exact syntax before relying on it.

### 9.6 Longer term: encrypted secrets in git

If you want the GitOps loop to own Secrets again, use Sealed Secrets or SOPS with age. Both keep only ciphertext in git, which is safe in a public repo. Until then, out-of-band `kubectl` Secrets are fine for three keys.

## 10. Purge the file from history

Do this after the keys are rotated. It cleans the repo, but anyone who already copied the keys still has them.

Before you start: pause every agent that pushes to office-plan (Buzz workers, OpenCode, Cursor on ai-nuc, MacBook sessions). An old clone that pushes or merges after the rewrite brings the leaked commit back.

On the **Mac**:

```bash
brew install git-filter-repo         # needs 2.47 or later for --sensitive-data-removal
git filter-repo --version

cd ~/tmp && rm -rf office-plan-scrub
git clone https://github.com/bryanwills/office-plan.git office-plan-scrub
cd office-plan-scrub
git filter-repo --sensitive-data-removal --invert-paths --path gitops/buzz-agents/secret.yaml
```

Save the output. Note the `NOTE: First Changed Commit(s)` line. Then check:

```bash
git log --all --oneline -- gitops/buzz-agents/secret.yaml        # expect nothing
git log --all -p | grep -cE 'nsec1[02-9ac-hj-np-z]{58}'           # expect 0
grep -c '^refs/pull/.*/head$' .git/filter-repo/changed-refs 2>/dev/null || echo 0
git for-each-ref --format='%(refname)' | head -20
```

git-filter-repo removes the `origin` remote on purpose. Add it back and force-push every branch and tag:

```bash
git remote add origin https://github.com/bryanwills/office-plan.git
git push --force --mirror origin
```

`--mirror` also deletes remote branches that aren't in this clone. The `--sensitive-data-removal` run fetches every ref first, so all branches (`backup/ai-nuc-main-2026-09-27`, `claude/*`) should be present. Check the `for-each-ref` list before pushing. Any `refs/pull/*` failures are expected.

After the push:

1. Re-clone on every machine (Mac, ai-nuc, MacBook, Coder workspaces), or hard-reset each clone to the new `origin/main`. Never merge old history in.
2. In Argo CD, hard-refresh `buzz-agents` and the root app so they pick up the new commit IDs.
3. The old commit stays viewable by its SHA on GitHub until GitHub garbage-collects it. GitHub Support only removes cached views when the data can't be rotated. Since you rotated, this is optional. If you ask anyway, send the repo name, the first-changed-commit line and the count of affected PRs, never the key values.

## 11. Make the repo private?

Worth considering, with one catch: `.github/workflows/docs.yml` publishes the docs site with GitHub Pages. Pages on a private repo needs a paid GitHub plan. If you stay on Free, making the repo private takes the site down.

Making it private doesn't un-leak anything. It mostly protects you from the next mistake while you put 9.1 to 9.5 in place.

## 12. Done checklist

- [ ] Old pubkeys recorded
- [ ] New keys generated and saved in the password manager
- [ ] New pubkeys added to the relay
- [ ] Commit A (`Prune=false`) synced and verified
- [ ] Commit B (file removed, kustomization updated, `.gitignore` added) synced, Secret still present
- [ ] Live Secret untracked, app Synced
- [ ] New Secret applied, agents restarted and seen with new pubkeys
- [ ] Old pubkeys removed from relay and allowlists
- [ ] Local `.nsec` copies deleted
- [ ] History purged, force-pushed, every clone re-cloned
- [ ] `.gitleaks.toml`, pre-commit, CI scan, `AGENTS.md` in place
- [ ] Hooks installed on ai-nuc, MacBook, Coder image, runner image
- [ ] Private repo decision made

## Sources

- GitHub, Removing sensitive data from a repository: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository
- GitHub, Supported secret scanning patterns: https://docs.github.com/en/enterprise-cloud@latest/code-security/reference/secret-security/supported-secret-scanning-patterns
- git-filter-repo manual (`--sensitive-data-removal`, "Why is my origin removed?"): https://github.com/newren/git-filter-repo/blob/main/Documentation/git-filter-repo.txt
- gitleaks README and default config: https://github.com/gitleaks/gitleaks
- Argo CD sync options (`Prune=false`): https://argo-cd.readthedocs.io/en/stable/user-guide/sync-options/
- GitGuardian supported detectors: https://docs.gitguardian.com/secrets-detection/secrets-detection-engine/detectors/supported_credentials
- Buzz relay member management (`buzz-admin`): https://github.com/block/buzz/blob/main/NOSTR.md
- nak (Nostr CLI): https://github.com/fiatjaf/nak
