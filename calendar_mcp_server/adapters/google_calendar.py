"""
Google Calendar API adapter (same OAuth token as Gmail).

Requires shared `token.json` (see `scripts.google_auth_setup`).

Naive datetimes from the orchestrator (e.g. `2025-03-27T14:00:00`) are interpreted as
**wall clock time in `GOOGLE_CALENDAR_TIMEZONE`** (IANA name, e.g. `America/New_York`).
"""

from __future__ import annotations

import os
from datetime import date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from googleapiclient.discovery import build

from calendar_mcp_server.adapters.base import CalendarAdapter
from shared.google_oauth import get_credentials


def _calendar_tz_name() -> str:
    return os.environ.get("GOOGLE_CALENDAR_TIMEZONE", "UTC")


def _naive_local_to_event_datetime(naive_iso: str, tz: ZoneInfo) -> str:
    """RFC3339 dateTime for Calendar `event` resource (wall time in tz)."""
    naive = datetime.fromisoformat(naive_iso)
    dt = naive.replace(tzinfo=tz)
    return dt.isoformat()


def _rfc3339_to_naive_local(iso: str, tz: ZoneInfo) -> str:
    """Normalize API datetimes to naive local ISO for duplicate checks vs orchestrator."""
    s = iso
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    parsed = datetime.fromisoformat(s)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=tz)
    local = parsed.astimezone(tz).replace(tzinfo=None)
    return local.isoformat(timespec="seconds")


class GoogleCalendarAdapter(CalendarAdapter):
    def __init__(self) -> None:
        creds = get_credentials()
        self._service = build("calendar", "v3", credentials=creds, cache_discovery=False)
        self._tz_name = _calendar_tz_name()
        self._tz = ZoneInfo(self._tz_name)
        self._calendar_id = os.environ.get("GOOGLE_CALENDAR_ID", "primary")

    def create_event(
        self,
        title: str,
        start_iso: str,
        end_iso: str,
        location: str | None = None,
        description: str | None = None,
    ) -> dict[str, Any]:
        start_dt = _naive_local_to_event_datetime(start_iso, self._tz)
        end_dt = _naive_local_to_event_datetime(end_iso, self._tz)
        tz_name = self._tz_name
        send_updates = os.environ.get("GOOGLE_CALENDAR_SEND_UPDATES", "none")

        body: dict[str, Any] = {
            "summary": title,
            "description": description or "",
            "location": location or "",
            "start": {"dateTime": start_dt, "timeZone": tz_name},
            "end": {"dateTime": end_dt, "timeZone": tz_name},
        }
        inserted = (
            self._service.events()
            .insert(calendarId=self._calendar_id, body=body, sendUpdates=send_updates)
            .execute()
        )
        s = inserted.get("start", {})
        e = inserted.get("end", {})
        start_raw = s.get("dateTime") or s.get("date", "")
        end_raw = e.get("dateTime") or e.get("date", "")
        if "T" not in start_raw or "T" not in end_raw:
            return {"ok": True, "event": inserted, "note": "all-day or unexpected start/end shape"}

        ev = {
            "id": inserted.get("id"),
            "title": title,
            "start_iso": _rfc3339_to_naive_local(start_raw, self._tz),
            "end_iso": _rfc3339_to_naive_local(end_raw, self._tz),
            "location": location,
            "description": description,
        }
        return {"ok": True, "event": ev}

    def list_events(self, day_iso: str) -> list[dict[str, Any]]:
        d = date.fromisoformat(day_iso)
        start_local = datetime.combine(d, time.min, tzinfo=self._tz)
        end_exclusive = start_local + timedelta(days=1)
        resp = (
            self._service.events()
            .list(
                calendarId=self._calendar_id,
                timeMin=start_local.isoformat(),
                timeMax=end_exclusive.isoformat(),
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
        out: list[dict[str, Any]] = []
        for ev in resp.get("items", []):
            s = ev.get("start", {})
            e = ev.get("end", {})
            start_raw = s.get("dateTime") or s.get("date")
            end_raw = e.get("dateTime") or e.get("date")
            if not start_raw or not end_raw or "T" not in str(start_raw):
                continue
            out.append(
                {
                    "id": ev.get("id"),
                    "title": ev.get("summary", ""),
                    "start_iso": _rfc3339_to_naive_local(str(start_raw), self._tz),
                    "end_iso": _rfc3339_to_naive_local(str(end_raw), self._tz),
                    "location": ev.get("location"),
                    "description": ev.get("description"),
                }
            )
        return out
