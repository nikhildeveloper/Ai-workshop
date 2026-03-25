"""Email adapters: Gmail API."""

from email_mcp_server.adapters.base import EmailAdapter
from email_mcp_server.adapters.gmail import GmailAdapter

__all__ = ["EmailAdapter", "GmailAdapter"]
