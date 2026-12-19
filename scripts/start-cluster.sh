#!/usr/bin/env bash
# Start the local minikube cluster and the sample pods used by this demo.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if ! command -v minikube >/dev/null 2>&1; then
  echo "minikube is not installed." >&2
  echo "Install minikube, then re-run this script." >&2
  echo "On macOS with Homebrew: brew install minikube" >&2
  echo "Docs: https://minikube.sigs.k8s.io/docs/start/" >&2
  exit 1
fi

if ! command -v kubectl >/dev/null 2>&1; then
  echo "kubectl is not installed." >&2
  echo "Install kubectl, then re-run this script." >&2
  exit 1
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "docker is not installed. The minikube docker driver needs Docker." >&2
  exit 1
fi

docker_ready() {
  docker info >/dev/null 2>&1
}

if ! docker_ready; then
  echo "Docker daemon is not running."
  if [[ "$(uname -s)" == "Darwin" ]] && { [[ -d /Applications/Docker.app ]] || [[ -d "$HOME/Applications/Docker.app" ]]; }; then
    echo "Starting Docker Desktop..."
    open -a Docker
  else
    echo "Start Docker, then re-run this script." >&2
    exit 1
  fi
  for _ in $(seq 1 90); do
    if docker_ready; then
      break
    fi
    sleep 2
  done
  if ! docker_ready; then
    echo "Docker did not become ready." >&2
    docker info >&2 || true
    exit 1
  fi
  echo "Docker is ready."
fi

minikube_running() {
  local host
  host="$(minikube status --format '{{.Host}}' 2>/dev/null || true)"
  [[ "$host" == "Running" ]]
}

if minikube_running; then
  echo "minikube is already running."
else
  echo "Starting minikube with the docker driver..."
  minikube start --driver=docker
fi

kubectl config use-context minikube
current="$(kubectl config current-context)"
if [[ "$current" != "minikube" ]]; then
  echo "kubectl context is '$current'; expected 'minikube'." >&2
  exit 1
fi
echo "kubectl context: $current"

kubectl wait --for=condition=Ready node --all --timeout=120s
kubectl apply -f "$ROOT/manifests/sample-pods.yaml"
kubectl wait --for=condition=Ready pod/demo-web pod/demo-worker --timeout=180s
kubectl get pods -A -o wide
