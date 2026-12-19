#!/usr/bin/env bash
# Start one local k3s cluster and the sample pods used by this demo.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
K3S_BIN="${K3S_BIN:-/usr/local/bin/k3s}"
K3S_LOG="${K3S_LOG:-/tmp/k3s.log}"

if [[ ! -x "$K3S_BIN" ]]; then
  echo "k3s binary not found at $K3S_BIN" >&2
  echo "Install k3s, then re-run this script." >&2
  exit 1
fi

if ! pgrep -x k3s >/dev/null 2>&1 && ! pgrep -f '/k3s server' >/dev/null 2>&1; then
  echo "Starting k3s (host-gw; this VM kernel has no VXLAN)..."
  sudo "$K3S_BIN" server \
    --write-kubeconfig-mode 644 \
    --disable=traefik \
    --disable=servicelb \
    --disable=metrics-server \
    --snapshotter=native \
    --flannel-backend=host-gw \
    --disable-network-policy \
    >"$K3S_LOG" 2>&1 &
  echo $! | sudo tee /tmp/k3s.pid >/dev/null
fi

mkdir -p "$HOME/.kube"
for _ in $(seq 1 30); do
  if sudo test -f /etc/rancher/k3s/k3s.yaml; then
    sudo cp /etc/rancher/k3s/k3s.yaml "$HOME/.kube/config"
    sudo chown "$(id -u):$(id -g)" "$HOME/.kube/config"
    chmod 600 "$HOME/.kube/config"
    break
  fi
  sleep 1
done

export KUBECONFIG="$HOME/.kube/config"
for _ in $(seq 1 60); do
  if kubectl get nodes >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

kubectl wait --for=condition=Ready node --all --timeout=120s
kubectl apply -f "$ROOT/manifests/sample-pods.yaml"
kubectl wait --for=condition=Ready pod/demo-web pod/demo-worker --timeout=180s
kubectl get pods -A -o wide
