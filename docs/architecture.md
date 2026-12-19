# Architecture

One Kubernetes cluster, two shared MCP servers, two agents, and the Linux host.

- Kubernetes agent lists pods through the shared Kubernetes MCP at `127.0.0.1:8765`.
- Linux agent checks CPU through the shared Linux MCP at `127.0.0.1:8766`.
- The Kubernetes MCP talks to the cluster. The Linux MCP samples the Linux host.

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
