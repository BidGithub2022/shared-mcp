# shared mcp

One Kubernetes cluster, two shared MCP servers, two agents.

- **Shared Kubernetes MCP** (`http://127.0.0.1:8765/mcp`) lists pods.
- **Shared Linux MCP** (`http://127.0.0.1:8766/mcp`) reports host CPU usage.
- **Kubernetes agent** lists pods through the Kubernetes MCP only.
- **Linux agent** checks CPU through the Linux MCP only.

The MCP servers use Streamable HTTP, so more than one agent can share the same process. Agents do not spawn a private MCP copy.

This demo is one cluster. The two MCP servers stay separate by domain.

## Architecture

Standalone copy: [docs/architecture.md](docs/architecture.md).

```mermaid
flowchart LR
  k8sAgent["Kubernetes agent<br/>lists pods"]
  linuxAgent["Linux agent<br/>checks CPU"]
  k8sMcp["Shared Kubernetes MCP<br/>127.0.0.1:8765"]
  linuxMcp["Shared Linux MCP<br/>127.0.0.1:8766"]
  cluster["Kubernetes cluster"]
  host["Linux host"]

  k8sAgent -->|"list_pods"| k8sMcp
  linuxAgent -->|"cpu_usage"| linuxMcp
  k8sMcp -->|"kubeconfig"| cluster
  linuxMcp -->|"/proc/stat"| host
```

## Flow

Standalone copy: [docs/flow.md](docs/flow.md).

```mermaid
flowchart TD
  startCluster["Start cluster"]
  startServers["Start shared MCP servers"]
  k8sAgent["Kubernetes agent lists pods"]
  linuxAgent["Linux agent reads CPU"]

  startCluster --> startServers
  startServers --> k8sAgent
  k8sAgent --> linuxAgent
```

## Prerequisites

- Python 3.12+ with a venv
- A reachable Kubernetes cluster and `kubectl`
- `start-cluster.sh` expects k3s at `/usr/local/bin/k3s`
- On a Mac, a local cluster and `kubectl` must already work; then apply `manifests/sample-pods.yaml`. Do not rely on `start-cluster.sh` unless k3s is installed at that path.
- Linux MCP `cpu_usage` reads `/proc/stat` on the host that runs the server

## Setup

From the repo root:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Start the cluster

On a host with k3s at `/usr/local/bin/k3s`:

```bash
bash scripts/start-cluster.sh
```

That applies `manifests/sample-pods.yaml` (`demo-web`, `demo-worker`).

On a Mac, start or attach to a local cluster first, confirm `kubectl` works, then:

```bash
kubectl apply -f manifests/sample-pods.yaml
```

## Start the shared MCP servers

```bash
bash scripts/start-mcp.sh
```

Leave those processes running. Both agents talk to these same two servers:

- Kubernetes MCP: `http://127.0.0.1:8765/mcp`
- Linux MCP: `http://127.0.0.1:8766/mcp`

## Run the agents

```bash
bash scripts/run-agents.sh
```

Or separately:

```bash
.venv/bin/python agents/k8s_agent.py
.venv/bin/python agents/linux_agent.py
```

## How agents are bound

Each agent loads one binding file:

- `config/k8s-agent.json` → Kubernetes MCP URL `http://127.0.0.1:8765/mcp` and tool `list_pods`
- `config/linux-agent.json` → Linux MCP URL `http://127.0.0.1:8766/mcp` and tool `cpu_usage`

The agent process never opens kubeconfig or `/proc/stat`. Those stay on the MCP servers. A binding cannot call a tool outside its allow-list.

## Limits

- Single local cluster, not separate dev/test/prod
- Demo MCP servers listen on localhost only
- Agents are small MCP clients, not LLM planners
- `start-cluster.sh` is a k3s path; Mac users apply the sample pods after a working local cluster is up
