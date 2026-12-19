#!/usr/bin/env python3
"""Linux agent. Talks only to the shared Linux MCP server."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp_bind import call_bound_tool, load_binding  # noqa: E402

DEFAULT_BINDING = ROOT / "config" / "linux-agent.json"


async def run(binding_path: Path) -> dict:
    binding = load_binding(binding_path)
    return await call_bound_tool(binding, "cpu_usage")


def main() -> None:
    parser = argparse.ArgumentParser(description="Check CPU through the shared Linux MCP")
    parser.add_argument("--binding", default=str(DEFAULT_BINDING))
    args = parser.parse_args()
    payload = asyncio.run(run(Path(args.binding)))
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
