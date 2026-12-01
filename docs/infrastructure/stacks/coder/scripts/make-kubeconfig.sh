#!/usr/bin/env bash
# Run on littlecreek as root. Builds a kubeconfig for the coder-workspaces SA.
# Usage: make-kubeconfig.sh [output-path]
# With no argument, writes YAML to stdout. Never prints the token to the terminal.
set -euo pipefail

readonly NAMESPACE="coder-workspaces"
readonly SECRET_NAME="coder-token"
readonly CLUSTER_NAME="littlecreek"
readonly CLUSTER_SERVER="https://100.85.240.30:6443"
readonly CONTEXT_NAME="littlecreek"
readonly USER_NAME="coder"
readonly KUBECTL=(k3s kubectl)

usage() {
  cat <<'EOF'
Usage: make-kubeconfig.sh [output-path]

  output-path  File to write (mode 0600). If omitted, kubeconfig goes to stdout.

Run on littlecreek as root after Argo CD syncs gitops/coder-workspaces.
EOF
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  usage
  exit 0
fi

output_path="${1:-}"

wait_for_token_secret() {
  local attempts=0
  local max_attempts=120
  while (( attempts < max_attempts )); do
    if "${KUBECTL[@]}" -n "$NAMESPACE" get secret "$SECRET_NAME" &>/dev/null; then
      if "${KUBECTL[@]}" -n "$NAMESPACE" get secret "$SECRET_NAME" \
        -o jsonpath='{.data.token}' 2>/dev/null | grep -q .; then
        return 0
      fi
    fi
    sleep 2
    attempts=$((attempts + 1))
  done
  echo "Timed out waiting for $SECRET_NAME in namespace $NAMESPACE" >&2
  return 1
}

wait_for_token_secret

token_b64=$("${KUBECTL[@]}" -n "$NAMESPACE" get secret "$SECRET_NAME" -o jsonpath='{.data.token}')
ca_b64=$("${KUBECTL[@]}" -n "$NAMESPACE" get secret "$SECRET_NAME" -o jsonpath='{.data.ca\.crt}')

if [[ -z "$token_b64" || -z "$ca_b64" ]]; then
  echo "Secret $SECRET_NAME is missing token or ca.crt data" >&2
  exit 1
fi

token=$(printf '%s' "$token_b64" | base64 -d)

write_kubeconfig() {
  cat <<EOF
apiVersion: v1
kind: Config
clusters:
  - cluster:
      certificate-authority-data: ${ca_b64}
      server: ${CLUSTER_SERVER}
    name: ${CLUSTER_NAME}
contexts:
  - context:
      cluster: ${CLUSTER_NAME}
      namespace: ${NAMESPACE}
      user: ${USER_NAME}
    name: ${CONTEXT_NAME}
current-context: ${CONTEXT_NAME}
users:
  - name: ${USER_NAME}
    user:
      token: ${token}
EOF
}

umask 077
if [[ -n "$output_path" ]]; then
  write_kubeconfig >"$output_path"
  chmod 600 "$output_path"
  echo "Wrote kubeconfig to $output_path" >&2
else
  write_kubeconfig
fi

unset token token_b64