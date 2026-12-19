#!/usr/bin/env python3
"""Kubernetes agent. Talks only to the shared Kubernetes MCP server."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp_bind import call_bound_tool, load_binding  # noqa: E402

DEFAULT_BINDING = ROOT / "config" / "k8s-agent.json"


async def run(binding_path: Path, namespace: str | None) -> dict:
    binding = load_binding(binding_path)
    arguments = {"namespace": namespace} if namespace else {}
    return await call_bound_tool(binding, "list_pods", arguments)


def main() -> None:
    parser = argparse.ArgumentParser(description="List pods through the shared Kubernetes MCP")
    parser.add_argument("--binding", default=str(DEFAULT_BINDING))
    parser.add_argument("--namespace", default=None)
    args = parser.parse_args()
    payload = asyncio.run(run(Path(args.binding), args.namespace))
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
