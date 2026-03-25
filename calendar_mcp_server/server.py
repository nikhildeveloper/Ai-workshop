"""
Calendar MCP server (stdio).

Tools:
  - create_event: insert a meeting using naive local ISO datetimes
  - list_events: list events overlapping a calendar day (duplicate heuristic)

Run:
  PYTHONPATH=. python -m calendar_mcp_server.server
"""

from __future__ import annotations

import json
from pathlib import Path

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from calendar_mcp_server.store import get_calendar_adapter

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

mcp = FastMCP("Calendar MCP (learning)")


@mcp.tool()
def create_event(
    title: str,
    start_iso: str,
    end_iso: str,
    location: str | None = None,
    description: str | None = None,
) -> str:
    """
    Create a calendar event. Use start_iso/end_iso like 2025-03-27T14:00:00 (no timezone).
    """
    adapter = get_calendar_adapter()
    result = adapter.create_event(
        title=title,
        start_iso=start_iso,
        end_iso=end_iso,
        location=location,
        description=description,
    )
    return json.dumps(result, indent=2)


@mcp.tool()
def list_events(day_iso: str) -> str:
    """
    List events that overlap calendar day `day_iso` formatted YYYY-MM-DD.
    """
    adapter = get_calendar_adapter()
    return json.dumps(adapter.list_events(day_iso), indent=2)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
