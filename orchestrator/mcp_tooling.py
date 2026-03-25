"""
Helpers for calling MCP tools and parsing JSON text results.

The orchestrator talks to MCP servers only through ClientSession.call_tool —
this module keeps that boundary small and readable.
"""

from __future__ import annotations

import json
from typing import Any

from mcp import ClientSession


async def call_tool_json(session: ClientSession, name: str, arguments: dict) -> Any:
    """Invoke an MCP tool and parse its text payload as JSON."""
    result = await session.call_tool(name, arguments)
    text = _collect_text(result.content)
    return json.loads(text)


def _collect_text(content: list) -> str:
    parts: list[str] = []
    for block in content:
        # TextContent has .text; be defensive for learners reading traces
        t = getattr(block, "text", None)
        if t:
            parts.append(t)
    return "".join(parts).strip()
