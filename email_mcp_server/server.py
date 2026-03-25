"""
Email MCP server (stdio).

Exposes three tools:
  - list_unread_emails: Gmail unread summaries (see GMAIL_UNREAD_QUERY)
  - get_email: full body + metadata for one message id
  - label_email: add a user label; removes UNREAD for labels starting with processed

Run (from repo root):
  PYTHONPATH=. python -m email_mcp_server.server

The orchestrator spawns this module as a subprocess; you rarely run it alone
unless you are debugging the MCP server in isolation.
"""

from __future__ import annotations

import json
from pathlib import Path

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from email_mcp_server.store import get_email_adapter

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

mcp = FastMCP("Email MCP (learning)")


@mcp.tool()
def list_unread_emails() -> str:
    """
    Return JSON array of unread email summaries (id, from, subject, snippet, labels).
    """
    adapter = get_email_adapter()
    return json.dumps(adapter.list_unread(), indent=2)


@mcp.tool()
def get_email(email_id: str) -> str:
    """
    Return JSON for one email: id, from, subject, body, labels, read flag — or an error object.
    """
    adapter = get_email_adapter()
    return json.dumps(adapter.get_email(email_id), indent=2)


@mcp.tool()
def label_email(email_id: str, label: str) -> str:
    """
    Attach a label to a message. Use label 'processed-meetings' after calendar creation.
    """
    adapter = get_email_adapter()
    return json.dumps(adapter.label_email(email_id, label), indent=2)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
