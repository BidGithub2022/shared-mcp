#!/usr/bin/env bash
# Start the two shared MCP servers if they are not already listening.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/.venv/bin/python"
LOGDIR="${MCP_LOGDIR:-/tmp/shared-mcp-demo}"
mkdir -p "$LOGDIR"

if [[ ! -x "$PY" ]]; then
  echo "Missing venv at $ROOT/.venv. Create it and pip install -r requirements.txt." >&2
  exit 1
fi

export KUBECONFIG="${KUBECONFIG:-$HOME/.kube/config}"

start_one() {
  local name="$1" port="$2" script="$3"
  if ss -ltn | grep -q ":${port} "; then
    echo "$name already listening on $port"
    return
  fi
  echo "Starting $name on 127.0.0.1:$port"
  nohup "$PY" "$script" >"$LOGDIR/${name}.log" 2>&1 &
  echo $! >"$LOGDIR/${name}.pid"
}

start_one k8s-mcp 8765 "$ROOT/servers/k8s_mcp.py"
start_one linux-mcp 8766 "$ROOT/servers/linux_mcp.py"

for _ in $(seq 1 30); do
  if ss -ltn | grep -q ':8765 ' && ss -ltn | grep -q ':8766 '; then
    echo "Shared MCP servers are up:"
    echo "  Kubernetes MCP  http://127.0.0.1:8765/mcp"
    echo "  Linux MCP       http://127.0.0.1:8766/mcp"
    exit 0
  fi
  sleep 0.5
done

echo "MCP servers did not become ready. Logs in $LOGDIR" >&2
exit 1
