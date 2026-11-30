# buzz-agent-runner

OCI image for running **buzz-acp** with **buzz-agent** on Kubernetes (littlecreek k3s). It bundles the Buzz agent harness, the minimal ACP LLM agent, the Buzz CLI, and **buzz-dev-mcp** so pods can join `wss://buzz.bryanwills.dev` and call Ollama on ai-nuc over Tailscale.

Built from [block/buzz](https://github.com/block/buzz) at a pinned git ref (`BUZZ_REF`, default `main`). Environment variable names match the upstream crate READMEs (`BUZZ_PRIVATE_KEY`, `BUZZ_RELAY_URL`, `BUZZ_ACP_AGENT_COMMAND`, `BUZZ_AGENT_PROVIDER`, `OPENAI_COMPAT_*`, etc.).

## Contents

| Binary | Package |
|--------|---------|
| `buzz-acp` | `buzz-acp` |
| `buzz-agent` | `buzz-agent` |
| `buzz` | `buzz-cli` |
| `buzz-dev-mcp` | `buzz-dev-mcp` |

The entrypoint sets `BUZZ_ACP_AGENT_COMMAND=buzz-agent`, `BUZZ_ACP_MCP_COMMAND=/usr/local/bin/buzz-dev-mcp`, and maps role-specific model env from the Kubernetes ConfigMap.

## Build locally

```bash
cd images/buzz-agent-runner
docker build \
  --build-arg BUZZ_REF=main \
  -t ghcr.io/bryanwills/buzz-agent-runner:local .
```

Run (needs a real `BUZZ_PRIVATE_KEY` and relay reachability):

```bash
docker run --rm -it \
  -e BUZZ_PRIVATE_KEY="nsec1..." \
  -e BUZZ_RELAY_URL="wss://buzz.bryanwills.dev" \
  -e BUZZ_AGENT_PROVIDER=openai \
  -e OPENAI_COMPAT_BASE_URL="http://100.73.71.29:11434/v1" \
  -e OPENAI_COMPAT_API_KEY=ollama \
  -e OPENAI_COMPAT_MODEL="qwen3.8:27b" \
  -e BUZZ_AGENT_ROLE=worker \
  ghcr.io/bryanwills/buzz-agent-runner:local
```

## CI

GitHub Actions workflow `.github/workflows/buzz-agent-runner.yml` builds on push to `main` when this directory changes (or via `workflow_dispatch` with `buzz_ref`). Images publish to:

`ghcr.io/bryanwills/buzz-agent-runner:sha-<short>` and `:latest`

Make the package public on GHCR (or add an `imagePullSecret` on the cluster) before Argo CD sync.