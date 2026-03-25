"""
Email backend: Gmail API only (OAuth via `shared.google_oauth`).
"""

from __future__ import annotations

from email_mcp_server.adapters.base import EmailAdapter
from email_mcp_server.adapters.gmail import GmailAdapter

_adapter: EmailAdapter | None = None


def get_email_adapter() -> EmailAdapter:
    """Lazy singleton so the MCP server process creates one adapter only."""
    global _adapter
    if _adapter is None:
        _adapter = GmailAdapter()
    return _adapter
