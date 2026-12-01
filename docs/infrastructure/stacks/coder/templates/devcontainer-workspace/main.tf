terraform {
  required_version = ">= 1.9"

  required_providers {
    coder = {
      source  = "coder/coder"
      version = "~> 2.0"
    }
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
    envbuilder = {
      source  = "coder/envbuilder"
      version = "~> 1.0"
    }
  }
}

variable "docker_socket" {
  type        = string
  description = "(Optional) Docker socket URI"
  default     = ""
}

provider "coder" {}

provider "docker" {
  host = var.docker_socket != "" ? var.docker_socket : null
}

provider "envbuilder" {}

data "coder_provisioner" "me" {}
data "coder_workspace" "me" {}
data "coder_workspace_owner" "me" {}

data "coder_parameter" "repo_url" {
  name         = "repo_url"
  display_name = "Git repository URL"
  description  = "Optional. Clone and build .devcontainer via Envbuilder. Leave blank for an empty workspace on nexus-dev-base."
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

data "coder_parameter" "dotfiles_repo" {
  name         = "dotfiles_repo"
  display_name = "Dotfiles repository (optional)"
  description  = "HTTPS or SSH URL. Leave blank to skip."
  type         = "string"
  default      = ""
  mutable      = true
  order        = 4
}

data "coder_parameter" "cpu_cores" {
  name         = "cpu_cores"
  display_name = "CPU cores"
  type         = "number"
  default      = 4
  mutable      = true
  validation {
    min = 1
    max = 14
  }
  order = 5
}

data "coder_parameter" "memory_gb" {
  name         = "memory_gb"
  display_name = "Memory (GiB)"
  type         = "number"
  default      = 16
  mutable      = true
  validation {
    min = 2
    max = 48
  }
  order = 6
}

locals {
  repo_url         = trimspace(data.coder_parameter.repo_url.value)
  use_envbuilder   = local.repo_url != ""
  fallback_image   = "nexus-dev-base:latest"
  envbuilder_image = "ghcr.io/coder/envbuilder:v1.3.0"
  git_user_name    = data.coder_parameter.git_user_name.value
  git_user_email   = data.coder_parameter.git_user_email.value
  workspace_folder = local.use_envbuilder ? "/workspaces" : "/home/coder/workspace"
  memory_bytes     = data.coder_parameter.memory_gb.value * 1024 * 1024 * 1024
  envbuilder_env_base = {
    "ENVBUILDER_FALLBACK_IMAGE" : local.fallback_image,
    "CODER_AGENT_TOKEN" : coder_agent.main.token,
    "CODER_AGENT_URL" : replace(data.coder_workspace.me.access_url, "/localhost|127\\.0\\.0\\.1/", "host.docker.internal"),
    "ENVBUILDER_INIT_SCRIPT" : replace(coder_agent.main.init_script, "/localhost|127\\.0\\.0\\.1/", "host.docker.internal"),
  }
  envbuilder_env = merge(
    local.envbuilder_env_base,
    local.use_envbuilder ? {
      "ENVBUILDER_GIT_URL" : local.repo_url,
    } : {},
  )
  docker_env = [for k, v in local.envbuilder_env : "${k}=${v}"]
}

resource "docker_image" "envbuilder" {
  count        = local.use_envbuilder ? data.coder_workspace.me.start_count : 0
  name         = local.envbuilder_image
  keep_locally = true
}

resource "docker_volume" "home" {
  name = "coder-${data.coder_workspace.me.id}-home"
  lifecycle {
    ignore_changes = all
  }
  labels {
    label = "coder.owner"
    value = data.coder_workspace_owner.me.name
  }
  labels {
    label = "coder.workspace_id"
    value = data.coder_workspace.me.id
  }
}

resource "docker_volume" "workspaces" {
  count = local.use_envbuilder ? 1 : 0
  name  = "coder-${data.coder_workspace.me.id}-workspaces"
  lifecycle {
    ignore_changes = all
  }
  labels {
    label = "coder.owner"
    value = data.coder_workspace_owner.me.name
  }
  labels {
    label = "coder.workspace_id"
    value = data.coder_workspace.me.id
  }
}

resource "docker_container" "workspace_envbuilder" {
  count    = local.use_envbuilder ? data.coder_workspace.me.start_count : 0
  image    = local.envbuilder_image
  name     = "coder-${data.coder_workspace_owner.me.name}-${lower(data.coder_workspace.me.name)}"
  hostname = data.coder_workspace.me.name
  env      = local.docker_env
  cpus     = tostring(data.coder_parameter.cpu_cores.value)
  memory   = local.memory_bytes

  host {
    host = "host.docker.internal"
    ip   = "host-gateway"
  }

  volumes {
    container_path = "/workspaces"
    volume_name    = docker_volume.workspaces[0].name
    read_only      = false
  }

  volumes {
    container_path = "/home/coder"
    volume_name    = docker_volume.home.name
    read_only      = false
  }

  labels {
    label = "coder.workspace_id"
    value = data.coder_workspace.me.id
  }
}

resource "docker_image" "dev_base" {
  count        = local.use_envbuilder ? 0 : data.coder_workspace.me.start_count
  name         = local.fallback_image
  keep_locally = true
}

resource "docker_container" "workspace_devbase" {
  count    = local.use_envbuilder ? 0 : data.coder_workspace.me.start_count
  image    = local.fallback_image
  name     = "coder-${data.coder_workspace_owner.me.name}-${lower(data.coder_workspace.me.name)}"
  hostname = data.coder_workspace.me.name
  command  = ["sh", "-c", replace(coder_agent.main.init_script, "/localhost|127\\.0\\.0\\.1/", "host.docker.internal")]
  env      = ["CODER_AGENT_TOKEN=${coder_agent.main.token}"]
  cpus     = tostring(data.coder_parameter.cpu_cores.value)
  memory   = local.memory_bytes

  host {
    host = "host.docker.internal"
    ip   = "host-gateway"
  }

  volumes {
    container_path = "/home/coder"
    volume_name    = docker_volume.home.name
    read_only      = false
  }

  labels {
    label = "coder.workspace_id"
    value = data.coder_workspace.me.id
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
      gh auth status || echo "Run: gh auth login (device flow). Credentials persist on the home volume."
    fi
  EOT
}

module "dotfiles" {
  count                = trimspace(data.coder_parameter.dotfiles_repo.value) != "" ? data.coder_workspace.me.start_count : 0
  source               = "registry.coder.com/coder/dotfiles/coder"
  version              = "1.4.2"
  agent_id             = coder_agent.main.id
  dotfiles_uri         = trimspace(data.coder_parameter.dotfiles_repo.value)
  dotfiles_branch      = null
  default_dotfiles_uri = ""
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

module "jetbrains" {
  count           = data.coder_workspace.me.start_count
  source          = "registry.coder.com/coder/jetbrains/coder"
  version         = "1.4.1"
  agent_id        = coder_agent.main.id
  agent_name      = "main"
  folder          = local.workspace_folder
  coder_app_order = 4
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
}