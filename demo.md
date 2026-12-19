# Shared MCP demo record

Plain record of what was tried on this Mac and what happened. Nothing here was committed.

## 1. Shared MCP idea

One Kubernetes MCP (`http://127.0.0.1:8765/mcp`) and one Linux MCP (`http://127.0.0.1:8766/mcp`). The Kubernetes agent is bound only to the Kubernetes MCP. The Linux agent is bound only to the Linux MCP. Agents do not open kubeconfig or sample CPU themselves.

## 2. First local cluster attempt

`./scripts/start-cluster.sh` failed with: `k3s binary not found at /usr/local/bin/k3s`. k3s was not installed. The then-current kubectl context was a remote OpenShift context and was not reachable without credentials.

## 3. Minikube

Docker Desktop was started. minikube v1.39.0 was installed with Homebrew. `minikube start --driver=docker` brought up Kubernetes v1.37.0. `demo-web` and `demo-worker` were Running. kubectl context was `minikube`.

## 4. Dashboard

The minikube dashboard addon is enabled. Dashboard pods `kubernetes-dashboard` and `dashboard-metrics-scraper` were Running.

## 5. start-cluster.sh

`scripts/start-cluster.sh` was updated to start Docker if needed, start minikube with the docker driver, switch kubectl to minikube, apply `manifests/sample-pods.yaml`, and wait until `demo-web` and `demo-worker` are Ready. A later run succeeded. minikube was already running; both demo pods stayed 1/1 Running.

## 6. MCP on this Mac

`scripts/start-mcp.sh` was updated so it does not need `ss`. `servers/linux_mcp.py` still uses `/proc/stat` on Linux and Mach host CPU times on macOS. After the servers were up, the Kubernetes agent listed pods and the Linux agent read CPU.

## 7. Kubernetes chat

`.venv/bin/python agents/k8s_chat.py --question "list number of pods"` returned:

```
There are 12 pods.
```

The user later confirmed the same reply in Terminal.

## 8. Linux chat

The Linux chat answered CPU questions, including the bare word `cpu`. In Terminal, the user asked `number of pods` and `list number of pods` in the Linux chat; those were refused with the chat help text. The user then asked `cpu` and got `2.69%`.

## 9. Auth

Demo Bearer tokens were added. Own-server calls were allowed. No token returned HTTP 401. A cross-agent token returned HTTP 403. Current auth is these demo Bearer tokens, not OAuth2 JWT.

## 10. Delete pod

A delete-pod request was discussed. It should be denied by MCP tools and by a read-only cluster account. This was not implemented as a delete tool.

## 11. Event-driven crash handling

Event-driven crash handling was discussed. It was not built.
