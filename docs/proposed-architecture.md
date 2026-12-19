# Proposed architecture

Full view of the proposed infrastructure agentic system. Labels mark what the current local demo already has and what is still proposed.

## Diagram

```mermaid
flowchart TB
  subgraph agents ["Agents"]
    k8sAgent["Kubernetes agent<br/>EXISTS in demo"]
    linuxAgent["Linux agent<br/>EXISTS in demo"]
    netAgent["Network agent<br/>PROPOSED"]
    storAgent["Storage agent<br/>PROPOSED"]
  end

  subgraph auth ["Auth layer"]
    demoAuth["Demo Bearer tokens<br/>EXISTS: domain check,<br/>401 unauthenticated,<br/>403 cross-agent"]
    fullAuth["Authentication and authorization<br/>PROPOSED: domain + environment,<br/>read-only where required"]
  end

  subgraph mcpLocal ["Shared MCP, current demo environment"]
    k8sMcpLocal["Shared Kubernetes MCP<br/>EXISTS 127.0.0.1:8765"]
    linuxMcpLocal["Shared Linux MCP<br/>EXISTS 127.0.0.1:8766"]
  end

  subgraph mcpDev ["Shared MCP, dev PROPOSED"]
    k8sDev["Kubernetes MCP dev"]
    linuxDev["Linux MCP dev"]
    netDev["Network MCP dev"]
    storDev["Storage MCP dev"]
  end

  subgraph mcpTest ["Shared MCP, test PROPOSED"]
    k8sTest["Kubernetes MCP test"]
    linuxTest["Linux MCP test"]
    netTest["Network MCP test"]
    storTest["Storage MCP test"]
  end

  subgraph mcpProd ["Shared MCP, prod PROPOSED"]
    k8sProd["Kubernetes MCP prod"]
    linuxProd["Linux MCP prod"]
    netProd["Network MCP prod"]
    storProd["Storage MCP prod"]
  end

  subgraph infra ["Infrastructure targets"]
    localCluster["Local minikube cluster<br/>EXISTS in demo"]
    localHost["Local host<br/>EXISTS in demo"]
    envInfra["Dev / test / prod clusters,<br/>hosts, networks, storage<br/>PROPOSED"]
  end

  subgraph audit ["Audit layer PROPOSED"]
    splunk["Detailed action logs<br/>to Splunk"]
  end

  subgraph monitoring ["Monitoring layer PROPOSED"]
    prom["Call counts, errors, latency<br/>to Prometheus"]
  end

  subgraph events ["Optional event path PROPOSED"]
    crash["Pod crash event"]
  end

  k8sAgent --> demoAuth
  linuxAgent --> demoAuth
  k8sAgent -.-> fullAuth
  linuxAgent -.-> fullAuth
  netAgent -.-> fullAuth
  storAgent -.-> fullAuth

  demoAuth --> k8sMcpLocal
  demoAuth --> linuxMcpLocal

  fullAuth -.-> k8sDev
  fullAuth -.-> linuxDev
  fullAuth -.-> netDev
  fullAuth -.-> storDev
  fullAuth -.-> k8sTest
  fullAuth -.-> linuxTest
  fullAuth -.-> netTest
  fullAuth -.-> storTest
  fullAuth -.-> k8sProd
  fullAuth -.-> linuxProd
  fullAuth -.-> netProd
  fullAuth -.-> storProd

  k8sMcpLocal --> localCluster
  linuxMcpLocal --> localHost
  k8sDev -.-> envInfra
  linuxDev -.-> envInfra
  netDev -.-> envInfra
  storDev -.-> envInfra
  k8sTest -.-> envInfra
  linuxTest -.-> envInfra
  netTest -.-> envInfra
  storTest -.-> envInfra
  k8sProd -.-> envInfra
  linuxProd -.-> envInfra
  netProd -.-> envInfra
  storProd -.-> envInfra

  k8sMcpLocal -.-> splunk
  linuxMcpLocal -.-> splunk
  k8sDev -.-> splunk
  linuxDev -.-> splunk
  netDev -.-> splunk
  storDev -.-> splunk
  k8sMcpLocal -.-> prom
  linuxMcpLocal -.-> prom
  k8sDev -.-> prom
  linuxDev -.-> prom
  netDev -.-> prom
  storDev -.-> prom

  localCluster -.-> crash
  envInfra -.-> crash
  crash -.-> k8sAgent
```

## Legend

- **EXISTS in demo**: Kubernetes and Linux agents, one shared MCP per those domains, one local minikube environment, demo Bearer-token auth with domain allow/deny.
- **PROPOSED**: Network and storage agents and MCP servers; separate MCP servers for dev, test, and prod; auth that also binds environment and read-only access; Splunk audit logs; Prometheus metrics; optional pod-crash wake-up of the Kubernetes agent.
- Solid arrows are the current demo path. Dashed arrows are proposed paths.
- Agents share one MCP server per domain. They do not each spawn a private MCP copy.
- Current demo auth is local Bearer tokens, not OAuth2 JWT. Read-only delete denial and crash events were discussed, not built.

## Shared MCP and local MCP

The difference is where the MCP process lives. Shared MCP runs one server per domain and environment. Agents run in their own namespaces and call that server by MCP service URL with their own token. The MCP servers can run in the same cluster, in a separate namespace. Local MCP means every agent starts its own MCP process and talks to it on localhost. There is no shared MCP URL. Each copy needs its own credentials, patches, and audit setup.

### Shared MCP

Pros:

- One process per domain and environment, so patches, credentials, and policy land in one place.
- Agents stay thin: namespace, MCP URL, and token.
- Auth, audit, and metrics can be applied once per server.
- Matches shared environments where several agents need the same domain tools.

Cons:

- The shared server is a dependency. If it is down, every agent for that domain and environment is blocked.
- Network access, service identity, and token checks must be correct.
- A bad change on the shared server affects all callers.

### Local MCP

Pros:

- Simple on a developer machine: start the agent, it starts MCP on localhost.
- No shared service URL or cluster networking required.
- A local failure stays with that one agent process.

Cons:

- Every agent copy needs its own credentials, patches, and audit setup.
- Drift is likely: one agent can run an old MCP build or a different policy.
- Harder to enforce one domain and environment boundary across callers.
- More processes to run, watch, and log.

### Recommendation

Use shared MCP for shared environments. Use local MCP only on a developer machine.
