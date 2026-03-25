"""
Abstract calendar adapter — implement for Google Calendar API later.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class CalendarAdapter(ABC):
    """Minimal interface for this learning project."""

    @abstractmethod
    def create_event(
        self,
        title: str,
        start_iso: str,
        end_iso: str,
        location: str | None = None,
        description: str | None = None,
    ) -> dict[str, Any]:
        """Create an event. start_iso/end_iso are naive local ISO strings YYYY-MM-DDTHH:MM:SS."""

    @abstractmethod
    def list_events(self, day_iso: str) -> list[dict[str, Any]]:
        """Return events overlapping calendar day `day_iso` (YYYY-MM-DD)."""
