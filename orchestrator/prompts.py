"""
Prompts for the single LLM extraction step.

Keeping prompts in one module makes it obvious where "reasoning" is delegated
vs where deterministic Python (MCP calls) runs.
"""

from __future__ import annotations

import json

from shared.schemas import extraction_json_schema

# Sample prompt (also referenced from README). The model must return JSON only.
MEETING_EXTRACTION_SYSTEM = """You are an assistant that reads an email body and decides if it
schedules or confirms a meeting (video call, in-person sync, interview slot, etc.).

If it does NOT contain meeting information, return JSON:
{"contains_meeting": false, "meeting": null}

If it DOES, return JSON:
{"contains_meeting": true, "meeting": {
  "title": string,
  "date": "YYYY-MM-DD",
  "start_time": "HH:MM" (24-hour),
  "end_time": "HH:MM" (24-hour),
  "location": string or null,
  "description": string or null
}}

Rules:
- Use only information supported by the email; if end time missing, infer a reasonable default (e.g. +1h) only when the email clearly implies duration.
- If multiple meetings appear, extract the single clearest primary meeting.
- Output JSON only, no markdown, no prose.

JSON Schema (informative):
""" + json.dumps(extraction_json_schema(), indent=2)


def build_user_prompt(*, subject: str, body: str) -> str:
    """Wrap subject + body so the model sees the same shape a mailbox would."""
    return f"Subject: {subject}\n\nBody:\n{body}"
