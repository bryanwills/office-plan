#!/usr/bin/env bash
# Shows what is in ~/.agents (skills, plugins, lockfiles) without printing file contents.
# Run on the MacBook Pro and on ai-nuc. Safe: read-only, names and counts only.
set -euo pipefail
root="${1:-$HOME/.agents}"
echo "== $(hostname -s) : $root"
[ -d "$root" ] || { echo "missing: $root"; exit 0; }
echo "-- top level"; ls -la "$root"
echo "-- skills (folders with SKILL.md)"
find "$root" -maxdepth 4 -name SKILL.md -print 2>/dev/null | sed "s#^$root/##" | sort
echo "-- skill count: $(find "$root" -maxdepth 4 -name SKILL.md 2>/dev/null | wc -l | tr -d ' ')"
echo "-- lockfiles"; find "$root" -maxdepth 2 \( -name 'skills-lock.json' -o -name '*.lock' -o -name 'package.json' \) -print 2>/dev/null
echo "-- symlinks pointing elsewhere"; find "$root" -maxdepth 3 -type l -exec ls -l {} \; 2>/dev/null | head -50
echo "-- other agent skill dirs OpenCode also reads"
for d in "$HOME/.config/opencode/skills" "$HOME/.claude/skills"; do
  [ -d "$d" ] && echo "$d: $(find "$d" -maxdepth 3 -name SKILL.md | wc -l | tr -d ' ') skills" || echo "$d: none"
done
echo "-- size"; du -sh "$root" 2>/dev/null
