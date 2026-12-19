#!/usr/bin/env python3
"""Shared Linux MCP server. Reports CPU usage for this host."""

from __future__ import annotations

import os
import socket
import time

from mcp.server.mcpserver import MCPServer

HOST = os.environ.get("LINUX_MCP_HOST", "127.0.0.1")
PORT = int(os.environ.get("LINUX_MCP_PORT", "8766"))
SAMPLE_SECONDS = float(os.environ.get("LINUX_CPU_SAMPLE_SECONDS", "1.0"))

mcp = MCPServer(
    name="shared-linux-mcp",
    instructions="Shared Linux host tools. cpu_usage measures this machine from /proc/stat.",
)


def _cpu_times() -> tuple[int, int]:
    with open("/proc/stat", encoding="utf-8") as fh:
        parts = fh.readline().split()
    values = [int(v) for v in parts[1:]]
    idle = values[3] + (values[4] if len(values) > 4 else 0)
    total = sum(values)
    return idle, total


@mcp.tool(description="Measure CPU usage percent on this Linux host.")
def cpu_usage() -> dict:
    idle1, total1 = _cpu_times()
    time.sleep(SAMPLE_SECONDS)
    idle2, total2 = _cpu_times()
    idle_delta = idle2 - idle1
    total_delta = total2 - total1
    if total_delta <= 0:
        raise RuntimeError("CPU counters did not advance")
    usage = round(100.0 * (1.0 - (idle_delta / total_delta)), 2)
    load1, load5, load15 = os.getloadavg()
    return {
        "hostname": socket.gethostname(),
        "cpu_usage_percent": usage,
        "sample_seconds": SAMPLE_SECONDS,
        "loadavg": {"1m": load1, "5m": load5, "15m": load15},
        "cpu_count": os.cpu_count(),
    }


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host=HOST, port=PORT)
