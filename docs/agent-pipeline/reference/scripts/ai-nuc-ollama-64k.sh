#!/usr/bin/env bash
# Run on ai-nuc. Makes sure qwen3.8:27b-64k exists and fits fully on the 3090 Ti.
# Agents and coding tools need at least 64k context (Ollama docs); the 24 GB card defaults to 32k.
# Read-only unless the model is missing. It does not edit the Ollama service; Phase 0 prints what to add.
set -euo pipefail
BASE=qwen3.8:27b
BIG=qwen3.8:27b-64k
CTX="${CTX:-65536}"
echo "== Ollama service overrides now:"; systemctl cat ollama 2>/dev/null | grep -E '^Environment=' || echo "(none)"
if ! ollama list | awk '{print $1}' | grep -qx "$BIG"; then
  echo "== creating $BIG with num_ctx $CTX"
  tmp="$(mktemp)"; printf 'FROM %s\nPARAMETER num_ctx %s\n' "$BASE" "$CTX" > "$tmp"
  ollama create "$BIG" -f "$tmp"; rm -f "$tmp"
fi
echo "== warming $BIG"
curl -s http://127.0.0.1:11434/api/generate -d "{\"model\":\"$BIG\",\"prompt\":\"ok\",\"stream\":false}" >/dev/null
ollama ps
echo "== PROCESSOR must say 100% GPU and CONTEXT must show $CTX."
echo "   If it shows any CPU share, rerun with CTX=49152 after: ollama rm $BIG"
