#!/usr/bin/env bash
# Copies ~/.agents into a clone of the private repo bryanwills/agent-skills and pushes a branch.
# Never touches ~/.agents itself. Scans for secrets before committing.
# Usage (Mac or ai-nuc):  bash scripts/sync-agent-skills.sh
set -euo pipefail
SRC="$HOME/.agents/"
DEST="$HOME/code/agent-skills"
BRANCH="claude/skills-sync-$(hostname -s)-$(date +%Y%m%d-%H%M)"
[ -d "$SRC" ] || { echo "no $SRC"; exit 1; }
[ -d "$DEST/.git" ] || gh repo clone bryanwills/agent-skills "$DEST"
cd "$DEST"
git fetch --quiet origin
git checkout --quiet -B "$BRANCH" origin/main 2>/dev/null || git checkout --quiet -b "$BRANCH"
rsync -a --delete --exclude '.git/' --exclude 'node_modules/' --exclude '.DS_Store' \
  --exclude '*.env' --exclude '.env*' --exclude '*.pem' --exclude '*.key' "$SRC" "$DEST/"
# Resolve symlinks that point outside the repo so the cluster gets real files.
find "$DEST" -type l ! -path '*/.git/*' | while read -r l; do
  t="$(readlink -f "$l" || true)"; [ -n "$t" ] && [ -e "$t" ] && { rm "$l"; cp -R "$t" "$l"; }
done
gitleaks dir "$DEST" --redact --no-banner --config "$HOME/.config/gitleaks/gitleaks.toml" \
  || { echo "gitleaks found something. Nothing committed."; exit 1; }
git add -A
git diff --cached --quiet && { echo "no changes"; exit 0; }
git commit --quiet -m "sync skills from $(hostname -s)"
git push --quiet -u origin "$BRANCH"
gh pr create --repo bryanwills/agent-skills --draft --base main --head "$BRANCH" \
  --title "Sync skills from $(hostname -s)" --body "Automated copy of ~/.agents. Review, then merge."
