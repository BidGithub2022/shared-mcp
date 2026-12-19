# Flow

Start the cluster, start the shared MCP servers, then run the agents.

- Kubernetes agent lists pods.
- Linux agent reads CPU.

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
