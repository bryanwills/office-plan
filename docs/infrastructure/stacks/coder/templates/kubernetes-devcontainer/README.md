# Kubernetes devcontainer (littlecreek)

Coder template for workspace Pods on the **littlecreek** k3s cluster. The control plane stays on netcup Docker; the **kubernetes** provisioner uses a mounted `~/.kube/config` scoped to namespace `coder-workspaces`.

Based on the official [kubernetes-devcontainer](https://github.com/coder/coder/tree/main/examples/templates/kubernetes-devcontainer) example, adapted for:

- `use_kubeconfig = true` and `namespace = coder-workspaces` (template variables)
- `local-path` PVCs for `/workspaces` and `/home/coder`
- `nexus-dev-base:latest` fallback (`imagePullPolicy: IfNotPresent`) imported into k3s containerd
- `ghcr.io/coder/envbuilder:v1.3.0` when `repo_url` is set
- Local Ollama / SearXNG env (no Coder registry paid AI modules)
- code-server, VS Code Desktop, and Cursor modules only (pinned versions in `main.tf`)

## Network (Tailscale)

Workspace Pods use the node's network path for egress. **littlecreek** is on Tailscale, so agents can reach tailnet services (for example `100.73.71.29` for Ollama and SearXNG) without extra CNI plugins. Coder agents connect back to the netcup dashboard URL over Tailscale.

## Prerequisites on littlecreek

1. Argo CD syncs `gitops/coder-workspaces` (RBAC SA, quota, token Secret).
2. Import the fallback image:

   ```bash
   docker save nexus-dev-base:latest | ssh little-creek 'k3s ctr images import -'
   ```

3. Optional later: pull envbuilder and dev-base from GHCR instead of manual import.

## Prerequisites on netcup

1. Kubeconfig at `/opt/stacks/coder/data/kube/config` (see `SETUP.md`).
2. Compose mount: `./data/kube/config:/home/coder/.kube/config:ro`
3. Coder provisioner: **kubernetes** with external clusters allowed if required by your Coder version.

## Push template

```bash
cd /opt/stacks/coder
coder templates push kubernetes-devcontainer -d templates/kubernetes-devcontainer --yes
```

Set template Terraform variables on first push if needed:

- `use_kubeconfig` = `true`
- `namespace` = `coder-workspaces`

## Create a workspace

```bash
coder create k8s-sandbox --template kubernetes-devcontainer
coder create k8s-app --template kubernetes-devcontainer \
  --parameter repo_url=https://github.com/bryanwills/office-plan
```

## Stateful PVC tradeoff

Each workspace owns two ReadWriteOnce PVCs. That is stateful by design (home, git creds, clones). On littlecreek, `local-path` binds to node disk. On AKS, map the same pattern to Azure Disk CSI with backup and retention policies. This does not violate a stateless *application* tier principle; it acknowledges that dev environments are inherently stateful.