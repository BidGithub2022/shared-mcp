#!/usr/bin/env python3
"""Shared host MCP server. Reports CPU usage for this machine."""

from __future__ import annotations

import ctypes
import ctypes.util
import os
import socket
import sys
import time

from mcp.server.mcpserver import MCPServer

HOST = os.environ.get("LINUX_MCP_HOST", "127.0.0.1")
PORT = int(os.environ.get("LINUX_MCP_PORT", "8766"))
SAMPLE_SECONDS = float(os.environ.get("LINUX_CPU_SAMPLE_SECONDS", "1.0"))

mcp = MCPServer(
    name="shared-linux-mcp",
    instructions="Shared host tools. cpu_usage measures this machine over a short sample.",
)


def _cpu_times_linux() -> tuple[int, int]:
    with open("/proc/stat", encoding="utf-8") as fh:
        parts = fh.readline().split()
    values = [int(v) for v in parts[1:]]
    idle = values[3] + (values[4] if len(values) > 4 else 0)
    total = sum(values)
    return idle, total


def _cpu_times_macos() -> tuple[int, int]:
    libc_name = ctypes.util.find_library("c") or "/usr/lib/libSystem.B.dylib"
    libc = ctypes.CDLL(libc_name, use_errno=True)

    mach_host_self = libc.mach_host_self
    mach_host_self.restype = ctypes.c_uint

    host_statistics = libc.host_statistics
    host_statistics.argtypes = [
        ctypes.c_uint,
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_uint),
        ctypes.POINTER(ctypes.c_uint),
    ]
    host_statistics.restype = ctypes.c_int

    host_cpu_load_info = 3
    cpu_state_max = 4
    ticks = (ctypes.c_uint * cpu_state_max)()
    count = ctypes.c_uint(cpu_state_max)
    kr = host_statistics(mach_host_self(), host_cpu_load_info, ticks, ctypes.byref(count))
    if kr != 0:
        raise RuntimeError(f"macOS host_statistics failed with kern_return {kr}")

    user, system, idle, nice = (int(ticks[i]) for i in range(cpu_state_max))
    total = user + system + idle + nice
    return idle, total


def _cpu_times() -> tuple[int, int]:
    if os.path.exists("/proc/stat"):
        return _cpu_times_linux()
    if sys.platform == "darwin":
        return _cpu_times_macos()
    raise RuntimeError("CPU sampling needs /proc/stat on Linux or host CPU times on macOS")


@mcp.tool(description="Measure CPU usage percent on this host.")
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
    from demo_auth import run_with_demo_auth

    run_with_demo_auth(
        mcp,
        host=HOST,
        port=PORT,
        binding_file="linux-agent.json",
        server_name="shared-linux-mcp",
    )
