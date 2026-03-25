"""Calendar backend: Google Calendar API only (OAuth via `shared.google_oauth`)."""

from __future__ import annotations

from calendar_mcp_server.adapters.base import CalendarAdapter
from calendar_mcp_server.adapters.google_calendar import GoogleCalendarAdapter

_adapter: CalendarAdapter | None = None


def get_calendar_adapter() -> CalendarAdapter:
    global _adapter
    if _adapter is None:
        _adapter = GoogleCalendarAdapter()
    return _adapter
