"""
End-to-end orchestrator: Email MCP → LLM → Calendar MCP → label email.

This file is the "main app" learners should read first after the README.
It wires together:
  1) MCP client sessions (stdio subprocesses) for Email + Calendar servers
  2) Python control flow (loops, duplicate check)
  3) One LLM call per email for classification + extraction (llm_extract.py)

Run from repository root:

  PYTHONPATH=. python -m orchestrator.main

Environment:
  cp .env.example .env
  # OPENAI_API_KEY recommended; MOCK_LLM=true skips extraction (no meetings)
"""

from __future__ import annotations

import asyncio
import os
import sys
from datetime import datetime
from pathlib import Path

# Repo root on sys.path so `shared`, `email_mcp_server`, etc. resolve reliably.
_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from orchestrator.llm_extract import extract_meeting_from_email
from orchestrator.mcp_tooling import call_tool_json


def _repo_root() -> Path:
    return _REPO_ROOT


def _stdio_params(module: str) -> StdioServerParameters:
    """Launch an MCP server as: python -m <module> with cwd = repo root."""
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", module],
        cwd=str(_repo_root()),
        env={**os.environ, "PYTHONPATH": str(_repo_root())},
    )


def meeting_to_iso_range(meeting) -> tuple[str, str]:
    """Convert extracted date + HH:MM into naive ISO strings for the calendar tool."""
    start = datetime.strptime(f"{meeting.date} {meeting.start_time}", "%Y-%m-%d %H:%M")
    end = datetime.strptime(f"{meeting.date} {meeting.end_time}", "%Y-%m-%d %H:%M")
    return (start.isoformat(timespec="seconds"), end.isoformat(timespec="seconds"))


def _is_duplicate(existing_events: list, title: str, start_iso: str) -> bool:
    """Very naive duplicate guard for learning — same day title + same start."""
    want_title = title.strip().lower()
    for ev in existing_events:
        if ev.get("start_iso") == start_iso and ev.get("title", "").strip().lower() == want_title:
            return True
    return False


async def process_one_email(email_session: ClientSession, cal_session: ClientSession, summary: dict) -> None:
    """Fetch full email, run LLM extraction, maybe create event, label processed."""
    email_id = summary["id"]
    full = await call_tool_json(email_session, "get_email", {"email_id": email_id})
    if full.get("error"):
        print(f"[skip] get_email failed for {email_id}: {full}")
        return

    subject = full.get("subject", "")
    body = full.get("body", "")
    extracted = extract_meeting_from_email(subject=subject, body=body)
    print(f"\n--- {email_id} ---\nSubject: {subject}\nLLM structured: {extracted.model_dump_json(indent=2)}")

    if not extracted.contains_meeting or extracted.meeting is None:
        print("No meeting — labeling as processed-no-meeting.")
        await call_tool_json(
            email_session,
            "label_email",
            {"email_id": email_id, "label": "processed-no-meeting"},
        )
        return

    m = extracted.meeting
    start_iso, end_iso = meeting_to_iso_range(m)

    same_day = await call_tool_json(cal_session, "list_events", {"day_iso": m.date})
    if _is_duplicate(same_day, m.title, start_iso):
        print("Duplicate detected (same title + start) — skipping create_event.")
        await call_tool_json(
            email_session,
            "label_email",
            {"email_id": email_id, "label": "processed-duplicate"},
        )
        return

    created = await call_tool_json(
        cal_session,
        "create_event",
        {
            "title": m.title,
            "start_iso": start_iso,
            "end_iso": end_iso,
            "location": m.location,
            "description": m.description,
        },
    )
    print(f"Calendar response: {created}")

    await call_tool_json(
        email_session,
        "label_email",
        {"email_id": email_id, "label": "processed-meetings"},
    )
    print("Labeled processed-meetings.")


async def run_pipeline() -> None:
    load_dotenv(_repo_root() / ".env")

    email_params = _stdio_params("email_mcp_server.server")
    cal_params = _stdio_params("calendar_mcp_server.server")

    # Keep both MCP servers alive for one orchestrator run (shared stdio subprocess lifetime).
    async with stdio_client(email_params) as (e_read, e_write):
        async with ClientSession(e_read, e_write) as email_session:
            await email_session.initialize()
            async with stdio_client(cal_params) as (c_read, c_write):
                async with ClientSession(c_read, c_write) as cal_session:
                    await cal_session.initialize()

                    tools_email = await email_session.list_tools()
                    tools_cal = await cal_session.list_tools()
                    print("Email MCP tools:", [t.name for t in tools_email.tools])
                    print("Calendar MCP tools:", [t.name for t in tools_cal.tools])

                    unread = await call_tool_json(email_session, "list_unread_emails", {})
                    print(f"Unread count: {len(unread)}")
                    for summary in unread:
                        await process_one_email(email_session, cal_session, summary)


def main() -> None:
    asyncio.run(run_pipeline())


if __name__ == "__main__":
    main()
