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
  host["Host"]

  k8sAgent -->|"list_pods"| k8sMcp
  linuxAgent -->|"cpu_usage"| linuxMcp
  k8sMcp -->|"kubeconfig"| cluster
  linuxMcp -->|"CPU sample"| host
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
- Docker, minikube, and `kubectl`
- `start-cluster.sh` uses a local minikube cluster with the docker driver
- On a Mac, install Docker Desktop and minikube (`brew install minikube`). The cluster script starts Docker if needed, starts minikube if it is not running, and switches `kubectl` to the minikube context. It does not use a remote OpenShift context.
- Linux MCP `cpu_usage` samples host CPU: `/proc/stat` on Linux, Mach host CPU times on macOS
- `start-mcp.sh` detects ports 8765 and 8766 with `lsof`, or a Python socket check if `lsof` is missing. It does not need `ss`.

## Setup

From the repo root:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Start the cluster

```bash
./scripts/start-cluster.sh
```

That starts Docker if needed, starts minikube with the docker driver if it is not already running, switches `kubectl` to the minikube context, and applies `manifests/sample-pods.yaml` (`demo-web`, `demo-worker`).

On a Mac, Docker Desktop and minikube must be installed. If minikube is missing, the script prints an install hint and exits.

## Start the shared MCP servers

```bash
./scripts/start-mcp.sh
```

Leave those processes running. Both agents talk to these same two servers:

- Kubernetes MCP: `http://127.0.0.1:8765/mcp`
- Linux MCP: `http://127.0.0.1:8766/mcp`

On a Mac this script works without `ss`. It switches `kubectl` to the minikube context before starting the Kubernetes MCP.

## Run the agents

```bash
./scripts/run-agents.sh
```

Or separately:

```bash
.venv/bin/python agents/k8s_agent.py
.venv/bin/python agents/linux_agent.py
```

On a Mac, the Linux agent still calls `cpu_usage` on the shared host MCP. The result includes `cpu_usage_percent`, `hostname`, and the short sample window.

## Chat with the Kubernetes agent

Start the cluster and MCP servers first, then open the terminal chat:

```bash
./scripts/start-cluster.sh
./scripts/start-mcp.sh
.venv/bin/python agents/k8s_chat.py
```

If the MCP servers are not running, the chat starts them with `./scripts/start-mcp.sh`.

The chat reads one question at a time and calls `list_pods` on the shared Kubernetes MCP at `http://127.0.0.1:8765/mcp`. It does not read kubeconfig.

Supported questions:

- `list pods`
- `list number of pods` or `count pods`

Anything else prints what the chat can do. Type `quit` to exit.

One question, then exit:

```bash
.venv/bin/python agents/k8s_chat.py --question "list number of pods"
```

## Chat with the Linux agent

Start the MCP servers first, then open the terminal chat:

```bash
./scripts/start-mcp.sh
.venv/bin/python agents/linux_chat.py
```

If port 8766 is down, the chat starts the MCP servers with `./scripts/start-mcp.sh`.

The chat reads one question at a time and calls `cpu_usage` on the shared Linux MCP at `http://127.0.0.1:8766/mcp` through `config/linux-agent.json`. It does not read host CPU itself.

Supported questions:

- `linux cpu`
- `what is cpu usage`

Anything else prints what the chat can do. Type `quit` to exit.

One question, then exit:

```bash
.venv/bin/python agents/linux_chat.py --question "linux cpu"
```

## How agents are bound

Each agent loads one binding file:

- `config/k8s-agent.json` → Kubernetes MCP URL `http://127.0.0.1:8765/mcp` and tool `list_pods`
- `config/linux-agent.json` → Linux MCP URL `http://127.0.0.1:8766/mcp` and tool `cpu_usage`

The agent process never opens kubeconfig or host CPU counters. Those stay on the MCP servers. A binding cannot call a tool outside its allow-list.

## Demo authentication and authorization

Each MCP server checks a Bearer token. Each agent binding carries its own demo token:

- Kubernetes agent: `demo-only-k8s-agent` in `config/k8s-agent.json`
- Linux agent: `demo-only-linux-agent` in `config/linux-agent.json`

These tokens are local demo values only. They are not production credentials, and this demo does not use an identity provider.

Rules:

- The Kubernetes agent may call the Kubernetes MCP.
- The Linux agent may call the Linux MCP.
- The Kubernetes agent is denied by the Linux MCP.
- The Linux agent is denied by the Kubernetes MCP.
- Calls with no token are denied.

Restart the MCP servers after changing tokens so the new checks load:

```bash
# stop the demo servers if they are already running, then:
./scripts/start-mcp.sh
```

## Limits

- Single local cluster, not separate dev/test/prod
- Demo MCP servers listen on localhost only
- Agents are small MCP clients, not LLM planners
- The Kubernetes chat is rule-based and answers pod list and pod count questions through the shared MCP
- The Linux chat is rule-based and answers CPU usage questions through the shared MCP
- Auth is a local demo token check, not a real identity provider
- `start-cluster.sh` uses local minikube with the docker driver, not k3s and not a remote cluster
