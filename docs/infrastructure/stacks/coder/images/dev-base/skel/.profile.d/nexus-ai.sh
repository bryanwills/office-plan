# Local AI defaults (Tailscale-reachable ai-nuc). Override in ~/.profile.d if needed.
export OLLAMA_HOST="${OLLAMA_HOST:-http://100.73.71.29:11434}"
export OLLAMA_API_BASE="${OLLAMA_API_BASE:-$OLLAMA_HOST}"
export OPENAI_BASE_URL="${OPENAI_BASE_URL:-http://100.73.71.29:11434/v1}"
export OPENAI_API_KEY="${OPENAI_API_KEY:-ollama}"
export SEARXNG_URL="${SEARXNG_URL:-http://100.73.71.29:8888}"