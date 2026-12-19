#!/usr/bin/env python3
"""Shared Kubernetes MCP server. One process, many agents."""

from __future__ import annotations

import os

from kubernetes import client, config
from kubernetes.config.config_exception import ConfigException
from mcp.server.mcpserver import MCPServer

HOST = os.environ.get("K8S_MCP_HOST", "127.0.0.1")
PORT = int(os.environ.get("K8S_MCP_PORT", "8765"))

mcp = MCPServer(
    name="shared-kubernetes-mcp",
    instructions="Shared Kubernetes tools for this cluster. list_pods returns live pod data.",
)


def _load_kube() -> None:
    kubeconfig = os.environ.get("KUBECONFIG", os.path.expanduser("~/.kube/config"))
    try:
        config.load_kube_config(config_file=kubeconfig)
    except ConfigException:
        config.load_incluster_config()


@mcp.tool(description="List pods in the Kubernetes cluster. Optional namespace filter.")
def list_pods(namespace: str | None = None) -> dict:
    _load_kube()
    v1 = client.CoreV1Api()
    if namespace:
        items = v1.list_namespaced_pod(namespace).items
    else:
        items = v1.list_pod_for_all_namespaces().items

    pods = []
    for pod in items:
        statuses = pod.status.container_statuses or []
        ready = sum(1 for s in statuses if s.ready)
        total = len(pod.spec.containers or [])
        pods.append(
            {
                "namespace": pod.metadata.namespace,
                "name": pod.metadata.name,
                "phase": pod.status.phase,
                "ready": f"{ready}/{total}",
                "node": pod.spec.node_name,
                "pod_ip": pod.status.pod_ip,
            }
        )
    pods.sort(key=lambda p: (p["namespace"] or "", p["name"] or ""))
    return {"cluster": "local", "count": len(pods), "pods": pods}


if __name__ == "__main__":
    from demo_auth import run_with_demo_auth

    run_with_demo_auth(
        mcp,
        host=HOST,
        port=PORT,
        binding_file="k8s-agent.json",
        server_name="shared-kubernetes-mcp",
    )
