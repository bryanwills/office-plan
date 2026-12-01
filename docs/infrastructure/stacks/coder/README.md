# Coder on netcup

Tailscale-only cloud dev environments for Bryan: browser (iPad, phone, laptop),
code-server in the dashboard, and VS Code, Cursor, or JetBrains Desktop over Coder SSH.

- **Server image:** `ghcr.io/coder/coder:v2.38.11`
- **Workspace default:** `nexus-dev-base:latest` (built from `images/dev-base/`)
- **Template:** `devcontainer-workspace` (Envbuilder when a repo URL is set, else empty dev-base workspace)
- **Local AI:** Ollama on ai-nuc (`100.73.71.29`), SearXNG, MCP hub (bearer token in workspace env, never in git)

Canonical host path: `/opt/stacks/coder/`. Full setup: [SETUP.md](SETUP.md).