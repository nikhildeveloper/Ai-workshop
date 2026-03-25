"""
Abstract email adapter — implement this for real Gmail (IMAP/API) later.

The MCP server's tools call into a single adapter instance so swapping backends
does not change MCP tool signatures.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class EmailAdapter(ABC):
    """Minimal interface used by this learning project's Email MCP server."""

    @abstractmethod
    def list_unread(self) -> list[dict[str, Any]]:
        """Return metadata for unread messages (id, subject, from, snippet, ...)."""

    @abstractmethod
    def get_email(self, email_id: str) -> dict[str, Any]:
        """Return one full message including body text."""

    @abstractmethod
    def label_email(self, email_id: str, label: str) -> dict[str, Any]:
        """Apply a label / folder name (e.g. 'processed-meetings')."""
