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

# Keep the Kubernetes MCP on the local minikube cluster, never a remote context.
if command -v kubectl >/dev/null 2>&1; then
  kubectl config use-context minikube >/dev/null
  current="$(kubectl config current-context)"
  if [[ "$current" != "minikube" ]]; then
    echo "kubectl context is '$current'; expected 'minikube'." >&2
    exit 1
  fi
fi

port_listening() {
  local port="$1"
  if command -v lsof >/dev/null 2>&1; then
    lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1
    return
  fi
  "$PY" - "$port" <<'PY'
import socket
import sys

port = int(sys.argv[1])
sock = socket.socket()
sock.settimeout(0.3)
try:
    sock.connect(("127.0.0.1", port))
except OSError:
    sys.exit(1)
else:
    sys.exit(0)
finally:
    sock.close()
PY
}

start_one() {
  local name="$1" port="$2" script="$3"
  if port_listening "$port"; then
    echo "$name already listening on $port"
    return
  fi
  echo "Starting $name on 127.0.0.1:$port"
  "$PY" - "$PY" "$script" "$LOGDIR/${name}.log" "$LOGDIR/${name}.pid" <<'PY'
import subprocess
import sys

py, script, logpath, pidpath = sys.argv[1:]
log = open(logpath, "w", encoding="utf-8")
proc = subprocess.Popen(
    [py, script],
    stdout=log,
    stderr=subprocess.STDOUT,
    stdin=subprocess.DEVNULL,
    start_new_session=True,
)
with open(pidpath, "w", encoding="utf-8") as fh:
    fh.write(str(proc.pid))
PY
}

start_one k8s-mcp 8765 "$ROOT/servers/k8s_mcp.py"
start_one linux-mcp 8766 "$ROOT/servers/linux_mcp.py"

for _ in $(seq 1 30); do
  if port_listening 8765 && port_listening 8766; then
    echo "Shared MCP servers are up:"
    echo "  Kubernetes MCP  http://127.0.0.1:8765/mcp"
    echo "  Linux MCP       http://127.0.0.1:8766/mcp"
    exit 0
  fi
  sleep 0.5
done

echo "MCP servers did not become ready. Logs in $LOGDIR" >&2
if [[ -f "$LOGDIR/k8s-mcp.log" ]]; then
  echo "----- k8s-mcp.log -----" >&2
  tail -n 40 "$LOGDIR/k8s-mcp.log" >&2 || true
fi
if [[ -f "$LOGDIR/linux-mcp.log" ]]; then
  echo "----- linux-mcp.log -----" >&2
  tail -n 40 "$LOGDIR/linux-mcp.log" >&2 || true
fi
exit 1
