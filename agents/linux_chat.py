#!/usr/bin/env python3
"""Terminal chat for the Linux agent. Talks only to the shared Linux MCP."""

from __future__ import annotations

import argparse
import asyncio
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mcp_bind import call_bound_tool, load_binding  # noqa: E402

DEFAULT_BINDING = ROOT / "config" / "linux-agent.json"
EXPECTED_MCP_URL = "http://127.0.0.1:8766/mcp"
START_MCP = ROOT / "scripts" / "start-mcp.sh"

HELP = (
    "I can report CPU usage. "
    'Try "linux cpu" or "what is cpu usage". '
    "Type quit to exit."
)


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def classify(question: str) -> str:
    q = _normalize(question)
    if not q:
        return "empty"
    if q in {"quit", "exit", "q"}:
        return "quit"
    if q in {"help", "?", "what can you do"}:
        return "help"
    if re.search(r"\bcpu\b", q) or "linux cpu" in q:
        return "cpu"
    return "unknown"


def format_answer(intent: str, payload: dict[str, Any] | None) -> str:
    if intent in {"help", "unknown"}:
        return HELP
    if intent == "empty":
        return "Ask a question. " + HELP
    result = (payload or {}).get("result") or {}
    usage = result.get("cpu_usage_percent")
    hostname = result.get("hostname") or "this host"
    sample = result.get("sample_seconds")
    if usage is None:
        raise RuntimeError("cpu_usage result is missing cpu_usage_percent")
    if sample is None:
        return f"CPU usage on {hostname} is {usage}%."
    return f"CPU usage on {hostname} is {usage}% over a {sample}s sample."


def mcp_listening() -> bool:
    import socket

    sock = socket.socket()
    sock.settimeout(0.3)
    try:
        sock.connect(("127.0.0.1", 8766))
    except OSError:
        return False
    else:
        return True
    finally:
        sock.close()


def ensure_mcp() -> None:
    if mcp_listening():
        return
    if not START_MCP.is_file():
        raise RuntimeError(f"Linux MCP is not running and {START_MCP} is missing")
    subprocess.run([str(START_MCP)], check=True, cwd=str(ROOT))
    if not mcp_listening():
        raise RuntimeError("Linux MCP did not start on 127.0.0.1:8766")


async def ask(binding: dict[str, Any], question: str) -> str:
    intent = classify(question)
    if intent in {"help", "unknown", "empty", "quit"}:
        return format_answer(intent, None)
    payload = await call_bound_tool(binding, "cpu_usage", {})
    if payload.get("mcp_url") != EXPECTED_MCP_URL:
        raise RuntimeError(f"chat must use {EXPECTED_MCP_URL}, got {payload.get('mcp_url')}")
    return format_answer(intent, payload)


async def chat_loop(binding: dict[str, Any]) -> None:
    print("Linux chat. " + HELP)
    while True:
        try:
            question = input("linux> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        intent = classify(question)
        if intent == "quit":
            return
        print(await ask(binding, question))


def main() -> None:
    parser = argparse.ArgumentParser(description="Chat with the shared Linux MCP")
    parser.add_argument("--binding", default=str(DEFAULT_BINDING))
    parser.add_argument("--question", default=None, help="Answer one question and exit")
    args = parser.parse_args()

    binding = load_binding(Path(args.binding))
    if binding.get("mcp_url") != EXPECTED_MCP_URL:
        raise SystemExit(f"binding mcp_url must be {EXPECTED_MCP_URL}")
    if "cpu_usage" not in binding.get("allowed_tools", []):
        raise SystemExit("binding must allow cpu_usage")

    ensure_mcp()

    if args.question is not None:
        print(asyncio.run(ask(binding, args.question)))
        return
    asyncio.run(chat_loop(binding))


if __name__ == "__main__":
    main()
