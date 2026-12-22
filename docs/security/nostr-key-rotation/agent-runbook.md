# RUNBOOK: rotate leaked Buzz Nostr keys (office-plan)

Human version: `guide.md` (same folder). Read it only if a step fails.

## RULES
- NEVER print, log, echo, commit or paste any `nsec`/private-key value. Redact as `nsec1<REDACTED>`.
- `[STOP:YES]` = halt, report, wait for Bryan's explicit yes. No yes = no action.
- Any check fails -> halt, report step id + output (redacted). Do not improvise.
- Never push to `main` except steps A1, A2 (Bryan-approved). Never merge.
- Prod change window: no cluster changes during Bryan's workday unless he says so.

## FACTS
- Repo: `bryanwills/office-plan` (public). Leak: `gitops/buzz-agents/secret.yaml`, commit `d07d188` (2026-12-20). Keys: `chief-of-staff`, `worker-0`, `worker-1`.
- Secret: `buzz-agent-keys`, ns `buzz-agents`. Consumers: `deployment/chief-of-staff` (env `BUZZ_PRIVATE_KEY`), `statefulset/worker` (file `/run/buzz/private-key`).
- Argo app `buzz-agents`: automated, `prune: true`, `selfHeal: true`. Root app same.
- Hosts: Mac = git + keys. `ssh little-creek` = kubectl (root, k3s; fallback `k3s kubectl`). netcup = relay at `/opt/stacks/buzz/deploy/compose`, use `./netcup.sh`, never `run.sh`.
- Tools: `nak` (`brew install nak`), `git-filter-repo` >= 2.47, `gitleaks` v8.
- Secret dir (Mac): `D=~/.secrets/buzz-agents-rotation` (umask 077).

## 0. PRECHECK
```bash
command -v nak git-filter-repo gitleaks && git filter-repo --version
ssh little-creek 'kubectl -n buzz-agents get secret buzz-agent-keys -o name; kubectl -n argocd get application buzz-agents -o jsonpath="{.status.sync.status}"'
```
CHECK: all tools present; filter-repo >= 2.47. Secret may be absent (then skip 1 using cluster; derive from git, no stdout).

## 1. OLD PUBKEYS
```bash
umask 077; D=~/.secrets/buzz-agents-rotation; mkdir -p "$D"
for k in chief-of-staff worker-0 worker-1; do
  ssh little-creek "kubectl -n buzz-agents get secret buzz-agent-keys -o jsonpath='{.data.$k}'" \
  | base64 -d | nak key public | nak encode npub > "$D/OLD-$k.npub"
done; cat "$D"/OLD-*.npub
```
CHECK: 3 lines, each `npub1...`.

## 2. NEW KEYS
```bash
for k in chief-of-staff worker-0 worker-1; do
  hex="$(nak key generate)"
  printf '%s' "$(printf '%s' "$hex" | nak encode nsec)" > "$D/NEW-$k.nsec"
  printf '%s' "$hex" | nak key public | nak encode npub > "$D/NEW-$k.npub"; unset hex
done
for f in "$D"/NEW-*.nsec; do [ "$(wc -c <"$f")" -eq 63 ] || echo "BAD $f"; done; cat "$D"/NEW-*.npub
```
CHECK: no `BAD`, 3 npubs. Tell Bryan to store the 3 nsec in his password manager. `[STOP:YES]` until he confirms stored.

## 3. RELAY: ADD NEW (netcup)
`[STOP:YES]` (changes relay membership)
```bash
cd /opt/stacks/buzz/deploy/compose && ./netcup.sh ps
./netcup.sh exec relay buzz-admin list-members > ~/members-before-rotation.txt
for p in <NEW_NPUB_CHIEF> <NEW_NPUB_W0> <NEW_NPUB_W1>; do ./netcup.sh exec relay buzz-admin add-member --pubkey "$p"; sleep 1; done
./netcup.sh exec relay buzz-admin list-members
```
CHECK: exit 0 each; 3 new npubs listed. Never run adds in parallel.

## A1. GIT: Prune=false
`[STOP:YES]` (push to main)
Edit `gitops/buzz-agents/secret.yaml` metadata only, add:
```yaml
  annotations:
    argocd.argoproj.io/sync-options: Prune=false
```
```bash
git add gitops/buzz-agents/secret.yaml
git commit -m "chore(buzz-agents): mark agent key Secret Prune=false before removing it from git"
git push origin main
# wait for Argo sync, then:
ssh little-creek "kubectl -n buzz-agents get secret buzz-agent-keys -o jsonpath='{.metadata.annotations.argocd\.argoproj\.io/sync-options}'"
```
CHECK: prints `Prune=false`. Else STOP.

## A2. GIT: REMOVE FROM GIT
`[STOP:YES]` (push to main)
```bash
git rm gitops/buzz-agents/secret.yaml
sed -i.bak '/^  - secret.yaml$/d' gitops/buzz-agents/kustomization.yaml && rm gitops/buzz-agents/kustomization.yaml.bak
printf '\n# Kubernetes Secrets are created out of band. Only *.example.yaml shapes live in git.\ngitops/**/secret.yaml\n' >> .gitignore
grep -n 'secret.yaml' gitops/buzz-agents/kustomization.yaml && echo FAIL || echo ok
git add -A gitops/buzz-agents .gitignore
git commit -m "fix(buzz-agents): stop managing agent key Secret from git"
git push origin main
# after sync:
ssh little-creek 'kubectl -n buzz-agents get secret buzz-agent-keys -o name'
```
CHECK: `ok`; secret still exists. If secret is GONE: go to B2 immediately (outage until done; no data loss).

## B1. UNTRACK LIVE SECRET
```bash
ssh little-creek '
kubectl -n buzz-agents annotate secret buzz-agent-keys argocd.argoproj.io/tracking-id- 2>/dev/null
kubectl -n buzz-agents label secret buzz-agent-keys app.kubernetes.io/instance- 2>/dev/null
kubectl -n argocd get application buzz-agents -o jsonpath="{.status.sync.status}"'
```
CHECK: `Synced`. Else STOP.

## B2. LOAD NEW KEYS + RESTART
`[STOP:YES]` (replaces prod Secret, restarts agents)
```bash
ssh little-creek 'umask 077; mkdir -p /root/buzz-keys-new'
scp "$D"/NEW-*.nsec little-creek:/root/buzz-keys-new/
ssh little-creek '
set -e; cd /root/buzz-keys-new
kubectl -n buzz-agents create secret generic buzz-agent-keys \
  --from-file=chief-of-staff=NEW-chief-of-staff.nsec \
  --from-file=worker-0=NEW-worker-0.nsec \
  --from-file=worker-1=NEW-worker-1.nsec \
  --dry-run=client -o yaml | kubectl apply -f -
shred -u ./*.nsec; cd /; rmdir /root/buzz-keys-new
kubectl -n buzz-agents rollout restart deployment/chief-of-staff statefulset/worker
kubectl -n buzz-agents rollout status deployment/chief-of-staff --timeout=180s
kubectl -n buzz-agents rollout status statefulset/worker --timeout=300s
kubectl -n buzz-agents get pods'
```
CHECK: rollouts complete; pods Running; each agent seen in Buzz under NEW npub (compare `$D/NEW-*.npub`). Also re-run step 1 logic against cluster -> must equal NEW npubs.

## B3. RELAY + ALLOWLISTS: REMOVE OLD
`[STOP:YES]` (revokes identities)
```bash
cd /opt/stacks/buzz/deploy/compose
for p in <OLD_NPUB_CHIEF> <OLD_NPUB_W0> <OLD_NPUB_W1>; do ./netcup.sh exec relay buzz-admin remove-member --pubkey "$p"; echo "exit $?"; sleep 1; done
./netcup.sh exec relay buzz-admin list-members
```
CHECK: exit 0 or 2 (2 = was not a member, ok). Old npubs absent.
Also replace old pubkeys in: `BUZZ_ACP_RESPOND_TO_ALLOWLIST` (any env/ConfigMap), Buzz desktop channel members, ai-nuc `~/.hermes/.env`. Report each location found.
Then on Mac, after Bryan confirms password manager has keys: `rm -P "$D"/*.nsec`

## C. FORENSICS (read-only, ai-nuc)
```bash
git config --show-origin --get-all core.hooksPath; ls -la "$(git rev-parse --git-path hooks)"
command -v gitleaks ggshield pre-commit
grep -n -- '--no-verify' ~/.zsh_history ~/.bash_history 2>/dev/null | tail
grep -rl 'buzz-agents/secret.yaml' ~/.local/share/opencode ~/.claude/projects 2>/dev/null | head
grep -rlE 'nsec1[02-9ac-hj-np-z]{58}' ~ --exclude-dir=.cache --exclude-dir=node_modules 2>/dev/null | head -50
```
REPORT: hooksPath, hooks present y/n, scanners present y/n, `--no-verify` y/n, harness that touched the file, file names (not contents) holding nsec. Do not delete found files. `[STOP:YES]` before removing any.

## D. PURGE HISTORY
Preconditions: B3 done. All agents that push to office-plan paused (Buzz workers, OpenCode, Cursor, MacBook sessions). Bryan confirms paused.
```bash
cd ~/tmp && rm -rf office-plan-scrub
git clone https://github.com/bryanwills/office-plan.git office-plan-scrub && cd office-plan-scrub
git filter-repo --sensitive-data-removal --invert-paths --path gitops/buzz-agents/secret.yaml 2>&1 | tee ../filter-repo.log
git log --all --oneline -- gitops/buzz-agents/secret.yaml | wc -l
git log --all -p | grep -cE 'nsec1[02-9ac-hj-np-z]{58}'
grep -c '^refs/pull/.*/head$' .git/filter-repo/changed-refs 2>/dev/null || echo 0
git for-each-ref --format='%(refname)'
grep 'First Changed Commit' ../filter-repo.log
```
CHECK: first two counts = 0; ref list includes every remote branch (`main`, `backup/*`, `claude/*`). Report all outputs.
`[STOP:YES]` (irreversible force-push of all refs)
```bash
git remote add origin https://github.com/bryanwills/office-plan.git
git push --force --mirror origin
```
CHECK: only `refs/pull/*` failures allowed. Then: tell Bryan to re-clone or `git fetch && git reset --hard origin/<branch>` on Mac, ai-nuc, MacBook, Coder workspaces; never merge old history. Hard-refresh Argo apps `buzz-agents` and root.
GitHub Support cache purge: optional (keys rotated). If Bryan wants it: give repo name, `First Changed Commit` line, PR count. Never key values.

## E. PREVENTION (branch `claude/secret-scanning`, no main)
`[STOP:YES]` before opening any PR.
1. `.gitleaks.toml` (repo root):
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
CHECK: `gitleaks git --config .gitleaks.toml --redact .` on a pre-purge clone -> 3 leaks; on purged clone -> 0.
2. `.pre-commit-config.yaml`: repo `https://github.com/gitleaks/gitleaks`, hook `gitleaks`, then `pre-commit autoupdate`.
3. `.github/workflows/secret-scan.yml`: on push + pull_request; checkout `fetch-depth: 0`; `docker run --rm -v "$PWD:/repo" ghcr.io/gitleaks/gitleaks:latest git /repo --config /repo/.gitleaks.toml --redact --exit-code 1`.
4. `AGENTS.md`: no secrets/nsec in git; Secrets out of band, `*.example.yaml` only, never in kustomization; no `--no-verify`/`SKIP=gitleaks`; branch only, never main. `CLAUDE.md`: "See AGENTS.md".
5. Report (do not run) for Bryan: enable non-provider patterns `gh api -X PATCH repos/bryanwills/office-plan -f 'security_and_analysis[secret_scanning_non_provider_patterns][status]=enabled'`; branch protection on main requiring `secret-scan`; install gitleaks + global hook with `--config ~/.config/gitleaks/gitleaks.toml` on ai-nuc, MacBook, Coder image, buzz-agent-runner image.

## F. FINAL REPORT
Per step: done / skipped / failed + redacted evidence. List open items. Never include key values.
