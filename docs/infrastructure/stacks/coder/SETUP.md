# Coder stack setup (netcup)

Tailscale-only control plane for cloud dev workspaces. Bryan works from any device
with the same home volume, GitHub auth, and local AI env (Ollama on ai-nuc).

**Host:** netcup VPS (Ubuntu, Docker 29, user `bryan` uid 1000, docker gid 982)  
**Stack path:** `/opt/stacks/coder`  
**Dashboard URL:** `https://netcup-gateway.taild5c0d3.ts.net:10443` (Tailscale only)

## 1. Copy files to netcup

From your Mac (repo root):

```bash
rsync -av --delete \
  docs/infrastructure/stacks/coder/ \
  netcup-gateway:/opt/stacks/coder/
```

Or clone/pull `office-plan` on the server and copy the folder into `/opt/stacks/coder`.

## 2. Create `.env` (secrets on server only)

```bash
cd /opt/stacks/coder
cp .env.example .env
POSTGRES_PASSWORD="$(openssl rand -hex 32)"
sed -i "s/CHANGE_ME_generate_with_openssl_rand_hex_32/${POSTGRES_PASSWORD}/g" .env
# Replace both placeholders (POSTGRES_PASSWORD and connection URL password)
grep -q '^POSTGRES_PASSWORD=' .env && echo "ok"
```

Ensure `CODER_ACCESS_URL` matches your Tailscale serve URL:

```bash
CODER_ACCESS_URL=https://netcup-gateway.taild5c0d3.ts.net:10443
```

Rebuild `CODER_PG_CONNECTION_URL` if needed:

```text
postgresql://coder:<same-password>@database/coder?sslmode=disable
```

## 3. Build the default workspace image

```bash
cd /opt/stacks/coder
docker build -t nexus-dev-base:latest images/dev-base
```

## 4. Start Coder

```bash
docker compose up -d
docker compose ps
```

Coder listens on `127.0.0.1:7080` only.

## 5. Publish with Tailscale (HTTPS)

```bash
tailscale serve --bg --https=10443 http://127.0.0.1:7080
tailscale serve status
```

Open `https://netcup-gateway.taild5c0d3.ts.net:10443` from a device on Tailscale.

## 6. First admin user

1. Complete the web wizard.
2. Create user **Bryan** (admin).

## 7. Coder CLI (netcup and Mac)

```bash
curl -L https://coder.com/install.sh | sh
coder login https://netcup-gateway.taild5c0d3.ts.net:10443
```

On netcup, run the same login so `coder templates push` works from the server.

## 8. Push the workspace template

```bash
cd /opt/stacks/coder
coder templates push devcontainer-workspace -d templates/devcontainer-workspace
```

## 9. Create a first workspace

**Empty sandbox (dev-base image):**

```bash
coder create my-sandbox --template devcontainer-workspace
```

**From a GitHub repo with `.devcontainer`:**

```bash
coder create my-app --template devcontainer-workspace \
  --parameter repo_url=https://github.com/bryanwills/my-app
```

## 10. Use from devices

| Device | How |
|--------|-----|
| iPad / phone | Tailscale + browser to dashboard, open **code-server** app |
| Mac VS Code | `coder config-ssh`, then Remote-SSH to `coder.<workspace-name>` |
| Mac Cursor | Dashboard **Cursor Desktop** button (after `coder config-ssh` / remote extension setup) |
| JetBrains | Dashboard **JetBrains** entries (Toolbox 2.7+) |

## 11. GitHub inside a workspace

```bash
gh auth login
```

Use GitHub device flow. Tokens live on the persistent home volume.

Optional later: GitHub OAuth App as Coder external auth for SSO.

## 12. New idea script

On Mac or inside a workspace (with `gh` authenticated):

```bash
./scripts/new-idea.sh my-cool-idea "One-line description"
./scripts/new-idea.sh my-cool-idea "Description" --create   # also runs coder create if logged in
```

## Verify

```bash
cd /opt/stacks/coder
docker compose ps
curl -fsS -o /dev/null -w "%{http_code}\n" http://127.0.0.1:7080/healthz
docker images | grep nexus-dev-base
coder templates list | grep devcontainer-workspace
```

From a workspace:

```bash
ollama list 2>/dev/null || curl -fsS http://100.73.71.29:11434/api/tags | head
curl -fsS "http://100.73.71.29:8888/search?q=test&format=json" | head -c 200
gh auth status
```

Tailscale must allow workspace containers to reach ai-nuc tailnet IPs (`100.73.71.29`).

## Kubernetes workspaces on littlecreek

Coder on netcup can provision workspaces on the **littlecreek** k3s cluster (`https://100.85.240.30:6443`, reachable from the Coder container over Tailscale). Docker-based `devcontainer-workspace` remains the default; `kubernetes-devcontainer` is for cluster rehearsal and eventual AKS parity.

### 1. GitOps on littlecreek

After this repo is pushed, Argo CD **root** picks up `gitops/argocd/apps/coder-workspaces.yaml` and syncs `gitops/coder-workspaces`:

- Namespace `coder-workspaces`, SA `coder`, Role (Pods, PVCs, Deployments, etc.), RoleBinding
- Long-lived token Secret `coder-token` (populated by the cluster; no token in git)
- ResourceQuota (12 CPU request, 24Gi memory request, 20 PVCs) and LimitRange defaults (250m CPU, 512Mi memory requests)

Confirm in Argo: application **coder-workspaces** is Healthy.

### 2. Kubeconfig for Coder

On **littlecreek** as root (after the Secret has data):

```bash
/opt/stacks/coder/scripts/make-kubeconfig.sh /root/coder-littlecreek.kubeconfig
# or copy scripts from the repo first:
# bash docs/infrastructure/stacks/coder/scripts/make-kubeconfig.sh /root/coder-littlecreek.kubeconfig
```

Copy to netcup (example):

```bash
scp little-creek:/root/coder-littlecreek.kubeconfig netcup-gateway:/opt/stacks/coder/data/kube/config
ssh netcup-gateway 'chmod 600 /opt/stacks/coder/data/kube/config'
```

`docker-compose.yml` mounts that file read-only at `/home/coder/.kube/config` inside the Coder container.

### 3. Import workspace images on littlecreek

Build on netcup (or anywhere), stream into k3s containerd:

```bash
docker save nexus-dev-base:latest | ssh little-creek 'k3s ctr images import -'
```

Envbuilder pulls from `ghcr.io/coder/envbuilder:v1.3.0` on first use, or pre-pull on the node if you prefer.

### 4. Push the Kubernetes template

On netcup:

```bash
cd /opt/stacks/coder
rsync or pull templates/kubernetes-devcontainer/
coder templates push kubernetes-devcontainer -d templates/kubernetes-devcontainer --yes
coder templates list | grep kubernetes-devcontainer
```

Ensure the template uses provisioner type **kubernetes** and Terraform defaults `use_kubeconfig=true`, `namespace=coder-workspaces`.

### 5. Create and verify

```bash
coder create k8s-test --template kubernetes-devcontainer
# optional repo:
coder create k8s-office --template kubernetes-devcontainer \
  --parameter repo_url=https://github.com/bryanwills/office-plan
```

From the workspace shell:

```bash
curl -fsS http://100.73.71.29:11434/api/tags | head
curl -fsS "http://100.73.71.29:8888/search?q=test&format=json" | head -c 200
```

On littlecreek:

```bash
sudo k3s kubectl -n coder-workspaces get pods,pvc
```

### Stateful PVC note

Kubernetes workspaces use **two PVCs per workspace** (`local-path` on littlecreek). That is intentional: home dirs, `gh` auth, and clones must survive Pod restarts. Platform workloads may stay stateless; dev workspaces are not. On AKS, use Azure Disk CSI PVCs with the same template and a managed storage class.

### Built-in starter template pitfalls

Do not rely on Coder's generic Kubernetes starter without a kubeconfig: you will see **Invalid attribute in provider configuration**. This repo's template sets `config_path` from `use_kubeconfig`. The starter may also pull paid AI modules (Claude Code, Codex); this template includes only code-server, VS Code Desktop, and Cursor, with Ollama env vars for local AI.

## Troubleshooting

| Symptom | Check |
|---------|--------|
| Cannot create workspace | Coder container in `docker` group: `group_add: ["982"]` in compose |
| Template push fails | `coder login`, Docker socket on host, disk space under `/opt/stacks` |
| Envbuilder build fails | Repo has valid `.devcontainer`; fallback image `nexus-dev-base:latest` exists |
| code-server extensions slow | First start may download VS Code server; see Coder startup logs |
| No Ollama from workspace | Tailscale routes from Docker `host-gateway` to tailnet; test curl from workspace shell |
| 404 on dashboard URL | `tailscale serve status`, `CODER_ACCESS_URL` matches serve URL |

## Retire the old code-server (requires Bryan's approval)

**Do not run this without explicit approval.**

The legacy code-server setup (if still running) is higher risk:

- May be reachable without Tailscale-only binding
- Password-only auth instead of Coder accounts and session model
- `sudo` inside the container
- Host paths such as `/var/www` mounted into the container

**Approval gate:** Bryan confirms traffic has moved to Coder and backups exist.

**Suggested steps after approval:**

1. Document the old unit name, compose path, and ports.
2. Stop and disable the old service; remove public Traefik routes if any.
3. Archive data from old volumes if needed.
4. Remove unused images to reclaim disk on `/opt/stacks`.

---

## Local AI (reference)

| Service | URL |
|---------|-----|
| Ollama (OpenAI-compatible) | `http://100.73.71.29:11434/v1` |
| Models | `qwen3.8:27b` (coding), `qwen3.5:9b` (fast) |
| SearXNG | `http://100.73.71.29:8888` |
| MCP hub | `http://100.90.171.127:8096/servers/<name>/mcp` (bearer token via env, never commit) |

Workspaces ship default Continue, OpenCode, and Aider configs pointing at Ollama.