"""Local demo authentication for the shared MCP servers.

Tokens in config/*-agent.json are demo-only. This is not a real identity provider.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import uvicorn
from starlette.types import ASGIApp, Receive, Scope, Send

ROOT = Path(__file__).resolve().parents[1]


def load_agent_auth(binding_file: str) -> tuple[str, str]:
    data = json.loads((ROOT / "config" / binding_file).read_text(encoding="utf-8"))
    agent = data.get("agent")
    token = data.get("token")
    if not agent or not token:
        raise ValueError(f"{binding_file} is missing agent or token")
    return str(agent), str(token)


def _header_map(scope: Scope) -> dict[str, str]:
    headers: dict[str, str] = {}
    for key, value in scope.get("headers") or []:
        headers[key.decode("latin-1").lower()] = value.decode("latin-1")
    return headers


async def _send_json(send: Send, status: int, payload: dict[str, Any]) -> None:
    body = json.dumps(payload).encode("utf-8")
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode("ascii")),
                (b"www-authenticate", b'Bearer realm="mcp-demo"'),
            ],
        }
    )
    await send({"type": "http.response.body", "body": body})


class DemoAuthMiddleware:
    """Require the matching agent Bearer token. Deny missing or foreign tokens."""

    def __init__(self, app: ASGIApp, *, allowed_agent: str, allowed_token: str, server_name: str):
        self.app = app
        self.allowed_agent = allowed_agent
        self.allowed_token = allowed_token
        self.server_name = server_name

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        auth = _header_map(scope).get("authorization", "")
        if not auth.lower().startswith("bearer ") or not auth[7:].strip():
            await _send_json(
                send,
                401,
                {
                    "error": "unauthenticated",
                    "error_description": f"{self.server_name} requires a Bearer token",
                },
            )
            return

        token = auth[7:].strip()
        if token != self.allowed_token:
            await _send_json(
                send,
                403,
                {
                    "error": "forbidden",
                    "error_description": (
                        f"{self.server_name} denied this token; "
                        f"only {self.allowed_agent} may call this server"
                    ),
                },
            )
            return

        await self.app(scope, receive, send)


def run_with_demo_auth(mcp: Any, *, host: str, port: int, binding_file: str, server_name: str) -> None:
    allowed_agent, allowed_token = load_agent_auth(binding_file)
    app = mcp.streamable_http_app(host=host)
    wrapped = DemoAuthMiddleware(
        app,
        allowed_agent=allowed_agent,
        allowed_token=allowed_token,
        server_name=server_name,
    )
    uvicorn.run(wrapped, host=host, port=port)
