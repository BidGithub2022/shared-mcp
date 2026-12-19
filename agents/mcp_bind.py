"""Bind an agent to one shared MCP URL and an allow-list of tools."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx2
from mcp import Client


def load_binding(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not data.get("mcp_url") or not data.get("allowed_tools"):
        raise ValueError(f"binding {path} is missing mcp_url or allowed_tools")
    if not data.get("token"):
        raise ValueError(f"binding {path} is missing token")
    return data


class DemoBearerAuth(httpx2.Auth):
    """Send the local demo Bearer token. Not a production credential."""

    def __init__(self, token: str | None):
        self.token = token

    def auth_flow(self, request: httpx2.Request):
        if self.token:
            request.headers["Authorization"] = f"Bearer {self.token}"
        yield request


def tool_payload(result: Any) -> Any:
    if getattr(result, "is_error", False):
        texts = [getattr(block, "text", str(block)) for block in result.content]
        raise RuntimeError("MCP tool error: " + " ".join(texts))
    structured = getattr(result, "structured_content", None)
    if structured is not None:
        return structured
    texts = [getattr(block, "text", "") for block in result.content if getattr(block, "text", None)]
    if len(texts) == 1:
        try:
            return json.loads(texts[0])
        except json.JSONDecodeError:
            return texts[0]
    return texts


async def call_bound_tool(binding: dict[str, Any], tool_name: str, arguments: dict | None = None) -> Any:
    if tool_name not in binding["allowed_tools"]:
        raise PermissionError(
            f"{binding['agent']} may not call {tool_name}; allowed={binding['allowed_tools']}"
        )
    async with Client(binding["mcp_url"], auth=DemoBearerAuth(binding.get("token"))) as client:
        listed = await client.list_tools()
        names = [tool.name for tool in listed.tools]
        if tool_name not in names:
            raise RuntimeError(f"{binding['mcp_url']} does not expose {tool_name}; has {names}")
        result = await client.call_tool(tool_name, arguments or {})
        return {
            "agent": binding["agent"],
            "mcp_url": binding["mcp_url"],
            "tools_on_server": names,
            "called": tool_name,
            "result": tool_payload(result),
        }
