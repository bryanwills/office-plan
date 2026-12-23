# GitOps layout (office-plan)

Kubernetes manifests for littlecreek k3s, synced by Argo CD in namespace `argocd`.

## Layout

| Path | Purpose |
|------|---------|
| `gitops/argocd/root-app.yaml` | App-of-apps **root** Application (apply once by hand). |
| `gitops/argocd/apps/` | Child Argo CD Application manifests watched by **root**. |
| `gitops/buzz-agents/` | Buzz agent swarm (Kustomize): chief-of-staff Deployment, worker StatefulSet, NetworkPolicy, ConfigMaps. |

## Bootstrap

1. Ensure Argo CD is running on littlecreek (`docs/infrastructure/stacks/argocd/SETUP.md`).
2. Register this repo in Argo CD if needed (public GitHub URL is enough for read-only sync).
3. Apply the root app:

```bash
sudo k3s kubectl apply -n argocd -f https://raw.githubusercontent.com/bryanwills/office-plan/main/gitops/argocd/root-app.yaml
```

4. In the Argo UI or CLI, sync **root**, then **buzz-agents** when the image and Secrets are ready.

## Secrets

Agent Nostr keys never live in git. See `gitops/buzz-agents/secret.example.yaml` for the expected Secret shape and `kubectl create secret` commands.

## Buzz agent image

Built by `.github/workflows/buzz-agent-runner.yml` and pushed to `ghcr.io/bryanwills/buzz-agent-runner`. Workloads in `gitops/buzz-agents` are pinned to an immutable `sha-<short>` tag (the short commit on main that CI built). Never point them at `:latest`: with `imagePullPolicy: IfNotPresent`, nodes keep whatever `:latest` they cached first. After a change under `images/buzz-agent-runner/` merges, wait for the workflow to finish, then bump every `buzz-agent-runner` reference to the new tag in one commit.