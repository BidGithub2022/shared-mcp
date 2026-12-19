#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/.venv/bin/python"
echo "=== kubernetes-agent ==="
"$PY" "$ROOT/agents/k8s_agent.py"
echo
echo "=== linux-agent ==="
"$PY" "$ROOT/agents/linux_agent.py"
