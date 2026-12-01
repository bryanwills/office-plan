# Kubernetes devcontainer (future)

This Coder stack runs on the netcup Docker socket today. The rehearsal path for
AKS-style workloads is the official [kubernetes-devcontainer](https://github.com/coder/coder/tree/main/examples/templates/kubernetes-devcontainer)
template on the **littlecreek** k3s cluster (`littlecreek`).

## Why not now

- Stateful workspace home directories need a **ReadWriteOnce PVC** per workspace.
  Plan storage class, backups, and volume retention before cutover.
- The control plane would move off netcup or become multi-provisioner; that is a
  deliberate migration, not a compose tweak.

## When ready

1. Install or upgrade Coder provisioner credentials for littlecreek.
2. Push `kubernetes-devcontainer` (or a fork of this repo's template) with envbuilder
   and the same `nexus-dev-base` fallback image imported into the cluster registry.
3. Mirror Tailscale or internal ingress so workspace agents can reach Ollama and SearXNG
   on the tailnet.

**Status:** documented only. Nothing deployed on littlecreek yet.