#!/usr/bin/env python3
"""Terminal chat for the Kubernetes agent. Talks only to the shared Kubernetes MCP."""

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

DEFAULT_BINDING = ROOT / "config" / "k8s-agent.json"
EXPECTED_MCP_URL = "http://127.0.0.1:8765/mcp"
START_MCP = ROOT / "scripts" / "start-mcp.sh"

HELP = (
    "I can list pods, or count them. "
    'Try "list pods" or "list number of pods". '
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
    count_hints = (
        "number of pods",
        "count pods",
        "pod count",
        "how many pods",
        "how many pod",
        "list number of pods",
    )
    if any(hint in q for hint in count_hints) or re.search(r"\b(count|number|how many)\b.*\bpods?\b", q):
        return "count"
    if re.search(r"\b(list|show|get)\b.*\bpods?\b", q) or q in {"pods", "list pods"}:
        return "list"
    return "unknown"


def _pod_lines(result: dict[str, Any]) -> list[str]:
    pods = result.get("pods") or []
    lines = []
    for pod in pods:
        lines.append(
            f"- {pod.get('namespace')}/{pod.get('name')} "
            f"{pod.get('ready')} {pod.get('phase')} on {pod.get('node')}"
        )
    return lines


def format_answer(intent: str, payload: dict[str, Any] | None) -> str:
    if intent == "help":
        return HELP
    if intent == "unknown":
        return HELP
    if intent == "empty":
        return "Ask a question. " + HELP
    result = (payload or {}).get("result") or {}
    count = result.get("count")
    if count is None:
        count = len(result.get("pods") or [])
    if intent == "count":
        noun = "pod" if count == 1 else "pods"
        return f"There are {count} {noun}."
    lines = [f"There are {count} pods:"]
    lines.extend(_pod_lines(result))
    return "\n".join(lines)


def mcp_listening() -> bool:
    import socket

    sock = socket.socket()
    sock.settimeout(0.3)
    try:
        sock.connect(("127.0.0.1", 8765))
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
        raise RuntimeError(f"Kubernetes MCP is not running and {START_MCP} is missing")
    subprocess.run([str(START_MCP)], check=True, cwd=str(ROOT))
    if not mcp_listening():
        raise RuntimeError("Kubernetes MCP did not start on 127.0.0.1:8765")


async def ask(binding: dict[str, Any], question: str) -> str:
    intent = classify(question)
    if intent in {"help", "unknown", "empty", "quit"}:
        return format_answer(intent, None)
    payload = await call_bound_tool(binding, "list_pods", {})
    if payload.get("mcp_url") != EXPECTED_MCP_URL:
        raise RuntimeError(f"chat must use {EXPECTED_MCP_URL}, got {payload.get('mcp_url')}")
    return format_answer(intent, payload)


async def chat_loop(binding: dict[str, Any]) -> None:
    print("Kubernetes chat. " + HELP)
    while True:
        try:
            question = input("k8s> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        intent = classify(question)
        if intent == "quit":
            return
        print(await ask(binding, question))


def main() -> None:
    parser = argparse.ArgumentParser(description="Chat with the shared Kubernetes MCP")
    parser.add_argument("--binding", default=str(DEFAULT_BINDING))
    parser.add_argument("--question", default=None, help="Answer one question and exit")
    args = parser.parse_args()

    binding = load_binding(Path(args.binding))
    if binding.get("mcp_url") != EXPECTED_MCP_URL:
        raise SystemExit(f"binding mcp_url must be {EXPECTED_MCP_URL}")
    if "list_pods" not in binding.get("allowed_tools", []):
        raise SystemExit("binding must allow list_pods")

    ensure_mcp()

    if args.question is not None:
        print(asyncio.run(ask(binding, args.question)))
        return
    asyncio.run(chat_loop(binding))


if __name__ == "__main__":
    main()
