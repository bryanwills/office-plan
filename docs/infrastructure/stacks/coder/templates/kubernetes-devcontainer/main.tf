terraform {
  required_version = ">= 1.9"

  required_providers {
    coder = {
      source  = "coder/coder"
      version = "~> 2.0"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.23"
    }
    envbuilder = {
      source  = "coder/envbuilder"
      version = "~> 1.0"
    }
  }
}

provider "coder" {}

provider "kubernetes" {
  config_path = var.use_kubeconfig ? "~/.kube/config" : null
}

provider "envbuilder" {}

data "coder_provisioner" "me" {}
data "coder_workspace" "me" {}
data "coder_workspace_owner" "me" {}

variable "use_kubeconfig" {
  type        = bool
  description = <<-EOF
  Use host kubeconfig? Set true when Coder runs outside the cluster (netcup Docker)
  with ~/.kube/config mounted. Set false only if Coder runs in-cluster with a
  ServiceAccount.
  EOF
  default     = true
}

variable "namespace" {
  type        = string
  default     = "coder-workspaces"
  description = "Kubernetes namespace for workspace Deployments and PVCs."
}

variable "storage_class" {
  type        = string
  default     = "local-path"
  description = "StorageClass for workspace PVCs on littlecreek."
}

data "coder_parameter" "repo_url" {
  name         = "repo_url"
  display_name = "Git repository URL"
  description  = "Optional. Clone and build .devcontainer via Envbuilder. Leave blank for nexus-dev-base."
  type         = "string"
  default      = ""
  mutable      = true
  order        = 1
}

data "coder_parameter" "git_user_name" {
  name         = "git_user_name"
  display_name = "Git user.name"
  type         = "string"
  default      = "Bryan Wills"
  mutable      = true
  order        = 2
}

data "coder_parameter" "git_user_email" {
  name         = "git_user_email"
  display_name = "Git user.email"
  type         = "string"
  default      = "bryanwi09@gmail.com"
  mutable      = true
  order        = 3
}

data "coder_parameter" "cpu" {
  type         = "number"
  name         = "cpu"
  display_name = "CPU"
  description  = "CPU limit (cores)."
  default      = 4
  icon         = "/emojis/1f5a5.png"
  mutable      = true
  validation {
    min = 1
    max = 12
  }
  order = 4
}

data "coder_parameter" "memory" {
  type         = "number"
  name         = "memory"
  display_name = "Memory"
  description  = "Memory limit (GiB)."
  default      = 8
  icon         = "/icon/memory.svg"
  mutable      = true
  validation {
    min = 2
    max = 24
  }
  order = 5
}

data "coder_parameter" "workspaces_volume_size" {
  name         = "workspaces_volume_size"
  display_name = "Workspaces disk (GiB)"
  description  = "Size of the /workspaces PVC."
  default      = 20
  type         = "number"
  icon         = "/emojis/1f4be.png"
  mutable      = false
  validation {
    min = 5
    max = 200
  }
  order = 6
}

data "coder_parameter" "home_disk_size" {
  name         = "home_disk_size"
  display_name = "Home disk (GiB)"
  description  = "Size of the /home/coder PVC."
  default      = 20
  type         = "number"
  icon         = "/emojis/1f4be.png"
  mutable      = false
  validation {
    min = 5
    max = 200
  }
  order = 7
}

locals {
  deployment_name  = "coder-${lower(data.coder_workspace.me.id)}"
  repo_url         = trimspace(data.coder_parameter.repo_url.value)
  use_envbuilder   = local.repo_url != ""
  fallback_image   = "nexus-dev-base:latest"
  envbuilder_image = "ghcr.io/coder/envbuilder:v1.3.0"
  git_user_name    = data.coder_parameter.git_user_name.value
  git_user_email   = data.coder_parameter.git_user_email.value
  workspace_folder = local.use_envbuilder ? "/workspaces" : "/home/coder/workspace"
  agent_access_url = data.coder_workspace.me.access_url
  pvc_labels = {
    "app.kubernetes.io/part-of" = "coder"
    "com.coder.resource"        = "true"
    "com.coder.workspace.id"    = data.coder_workspace.me.id
    "com.coder.workspace.name"  = data.coder_workspace.me.name
    "com.coder.user.id"         = data.coder_workspace_owner.me.id
    "com.coder.user.username"   = data.coder_workspace_owner.me.name
  }
  deploy_labels = merge(local.pvc_labels, {
    "app.kubernetes.io/name"     = "coder-workspace"
    "app.kubernetes.io/instance" = local.deployment_name
  })
  envbuilder_env = merge(
    {
      "CODER_AGENT_TOKEN" : coder_agent.main.token,
      "CODER_AGENT_URL" : local.agent_access_url,
      "ENVBUILDER_INIT_SCRIPT" : coder_agent.main.init_script,
      "ENVBUILDER_FALLBACK_IMAGE" : local.fallback_image,
    },
    local.use_envbuilder ? { "ENVBUILDER_GIT_URL" : local.repo_url } : {},
  )
}

resource "kubernetes_persistent_volume_claim_v1" "workspaces" {
  metadata {
    name      = "coder-${lower(data.coder_workspace.me.id)}-workspaces"
    namespace = var.namespace
    labels    = local.pvc_labels
    annotations = {
      "com.coder.user.email" = data.coder_workspace_owner.me.email
    }
  }
  wait_until_bound = false
  spec {
    access_modes       = ["ReadWriteOnce"]
    storage_class_name = var.storage_class
    resources {
      requests = {
        storage = "${data.coder_parameter.workspaces_volume_size.value}Gi"
      }
    }
  }
}

resource "kubernetes_persistent_volume_claim_v1" "home" {
  metadata {
    name      = "coder-${lower(data.coder_workspace.me.id)}-home"
    namespace = var.namespace
    labels    = local.pvc_labels
    annotations = {
      "com.coder.user.email" = data.coder_workspace_owner.me.email
    }
  }
  wait_until_bound = false
  spec {
    access_modes       = ["ReadWriteOnce"]
    storage_class_name = var.storage_class
    resources {
      requests = {
        storage = "${data.coder_parameter.home_disk_size.value}Gi"
      }
    }
  }
}

resource "kubernetes_deployment_v1" "main" {
  count = data.coder_workspace.me.start_count
  depends_on = [
    kubernetes_persistent_volume_claim_v1.workspaces,
    kubernetes_persistent_volume_claim_v1.home,
  ]
  wait_for_rollout = false
  metadata {
    name      = local.deployment_name
    namespace = var.namespace
    labels    = local.deploy_labels
    annotations = {
      "com.coder.user.email" = data.coder_workspace_owner.me.email
    }
  }

  spec {
    replicas = 1
    selector {
      match_labels = {
        "app.kubernetes.io/instance" = local.deployment_name
      }
    }
    strategy {
      type = "Recreate"
    }

    template {
      metadata {
        labels = {
          "app.kubernetes.io/name"     = "coder-workspace"
          "app.kubernetes.io/instance" = local.deployment_name
        }
      }
      spec {
        security_context {
          run_as_user     = 1000
          run_as_non_root = true
          fs_group        = 1000
        }

        container {
          name              = "dev"
          image             = local.use_envbuilder ? local.envbuilder_image : local.fallback_image
          image_pull_policy = "IfNotPresent"
          security_context {
            allow_privilege_escalation = false
            run_as_user                = 1000
            run_as_non_root            = true
          }

          command = local.use_envbuilder ? null : ["sh", "-c", coder_agent.main.init_script]

          dynamic "env" {
            for_each = local.use_envbuilder ? nonsensitive(local.envbuilder_env) : { "CODER_AGENT_TOKEN" = coder_agent.main.token }
            content {
              name  = env.key
              value = env.value
            }
          }

          resources {
            requests = {
              cpu    = "250m"
              memory = "512Mi"
            }
            limits = {
              cpu    = tostring(data.coder_parameter.cpu.value)
              memory = "${data.coder_parameter.memory.value}Gi"
            }
          }

          volume_mount {
            mount_path = "/workspaces"
            name       = "workspaces"
          }
          volume_mount {
            mount_path = "/home/coder"
            name       = "home"
          }
        }

        volume {
          name = "workspaces"
          persistent_volume_claim {
            claim_name = kubernetes_persistent_volume_claim_v1.workspaces.metadata[0].name
          }
        }
        volume {
          name = "home"
          persistent_volume_claim {
            claim_name = kubernetes_persistent_volume_claim_v1.home.metadata[0].name
          }
        }
      }
    }
  }
}

resource "coder_agent" "main" {
  arch = data.coder_provisioner.me.arch
  os   = "linux"
  dir  = local.workspace_folder

  startup_script = <<-EOT
    set -e
    if [ ! -f "$HOME/.init_done" ]; then
      if [ -d /etc/skel ] && [ "$(ls -A /etc/skel 2>/dev/null)" ]; then
        cp -rn /etc/skel/. "$HOME/" 2>/dev/null || true
      fi
      touch "$HOME/.init_done"
    fi
    git config --global user.name "${local.git_user_name}"
    git config --global user.email "${local.git_user_email}"
  EOT

  env = {
    GIT_AUTHOR_NAME     = local.git_user_name
    GIT_AUTHOR_EMAIL    = local.git_user_email
    GIT_COMMITTER_NAME  = local.git_user_name
    GIT_COMMITTER_EMAIL = local.git_user_email
    OLLAMA_HOST         = "http://100.73.71.29:11434"
    OLLAMA_API_BASE     = "http://100.73.71.29:11434"
    OPENAI_BASE_URL     = "http://100.73.71.29:11434/v1"
    OPENAI_API_KEY      = "ollama"
    SEARXNG_URL         = "http://100.73.71.29:8888"
  }

  metadata {
    display_name = "CPU Usage"
    key          = "0_cpu_usage"
    script       = "coder stat cpu"
    interval     = 10
    timeout      = 1
  }

  metadata {
    display_name = "RAM Usage"
    key          = "1_ram_usage"
    script       = "coder stat mem"
    interval     = 10
    timeout      = 1
  }

  metadata {
    display_name = "Workspaces disk"
    key          = "3_workspaces_disk"
    script       = "coder stat disk --path /workspaces"
    interval     = 60
    timeout      = 1
  }

  metadata {
    display_name = "Home disk"
    key          = "4_home_disk"
    script       = "coder stat disk --path $${HOME}"
    interval     = 60
    timeout      = 1
  }
}

resource "coder_script" "workspace_bootstrap" {
  count        = data.coder_workspace.me.start_count
  agent_id     = coder_agent.main.id
  display_name = "Workspace bootstrap"
  icon         = "/icon/code.svg"
  run_on_start = true
  script       = <<-EOT
    set -e
    mkdir -p "$HOME/workspace" "$HOME/.continue" "$HOME/.config/opencode"
    for f in .continue/config.yaml .config/opencode/opencode.json .aider.conf.yml; do
      skel="$HOME/$f"
      seed="/etc/skel/$f"
      if [ ! -f "$skel" ] && [ -f "$seed" ]; then
        mkdir -p "$(dirname "$skel")"
        cp "$seed" "$skel"
      fi
    done
    if command -v gh >/dev/null 2>&1; then
      gh auth status || echo "Run: gh auth login (device flow). Credentials persist on the home PVC."
    fi
  EOT
}

module "code-server" {
  count    = data.coder_workspace.me.start_count
  source   = "registry.coder.com/coder/code-server/coder"
  version  = "1.6.0"
  agent_id = coder_agent.main.id
  order    = 1
  folder   = local.workspace_folder
  extensions = [
    "Continue.continue",
    "eamodio.gitlens",
    "ms-python.python",
    "dbaeumer.vscode-eslint",
    "esbenp.prettier-vscode",
    "GitHub.vscode-pull-request-github",
  ]
}

module "vscode" {
  count    = data.coder_workspace.me.start_count
  source   = "registry.coder.com/coder/vscode-desktop/coder"
  version  = "1.3.0"
  agent_id = coder_agent.main.id
  order    = 2
  folder   = local.workspace_folder
}

module "cursor" {
  count    = data.coder_workspace.me.start_count
  source   = "registry.coder.com/coder/cursor/coder"
  version  = "1.4.2"
  agent_id = coder_agent.main.id
  order    = 3
  folder   = local.workspace_folder
}

resource "coder_metadata" "workspace_info" {
  count       = data.coder_workspace.me.start_count
  resource_id = coder_agent.main.id
  item {
    key   = "mode"
    value = local.use_envbuilder ? "envbuilder" : "dev-base"
  }
  item {
    key   = "repo"
    value = local.use_envbuilder ? local.repo_url : "(empty)"
  }
  item {
    key   = "fallback image"
    value = local.fallback_image
  }
  item {
    key   = "cluster"
    value = "littlecreek (${var.namespace})"
  }
}