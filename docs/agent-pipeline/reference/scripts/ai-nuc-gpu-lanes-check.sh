#!/usr/bin/env bash
# Run on ai-nuc. Measures how two agent lanes share the 3090 Ti with the current Ollama settings.
# Read-only: it only sends two test prompts. Run once with OLLAMA_NUM_PARALLEL=1 (default plan) and,
# if you want to compare, once after setting OLLAMA_NUM_PARALLEL=2 in the Ollama override.
set -euo pipefail
M="${MODEL:-qwen3.8:27b-64k}"
U=http://127.0.0.1:11434
ask() { curl -s "$U/api/generate" -d "{\"model\":\"$M\",\"prompt\":\"Write a 200-word plan for a recipe app feature. Lane $1.\",\"stream\":false,\"options\":{\"num_predict\":300}}" \
        | jq -r '"lane '"$1"': total \(.total_duration/1e9|floor)s, load \(.load_duration/1e9|floor)s, \(.eval_count) tokens at \((.eval_count/(.eval_duration/1e9))|floor) tok/s"'; }
echo "== settings"; systemctl cat ollama | grep -E 'OLLAMA_(NUM_PARALLEL|CONTEXT_LENGTH|KV_CACHE_TYPE|FLASH_ATTENTION|MAX_LOADED_MODELS)' || true
echo "== warm up"; ask 0 >/dev/null
echo "== one lane alone"; ask 1
echo "== two lanes at once"; ask A & ask B & wait
echo "== GPU"; nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader
ollama ps
echo "Read it like this: PROCESSOR must stay 100% GPU. If two lanes at once take about twice as long as one,"
echo "Ollama is queueing (expected with NUM_PARALLEL=1, and fine). If PROCESSOR shows any CPU, the setting"
echo "does not fit in 24 GB: go back to NUM_PARALLEL=1."
