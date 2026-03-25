"""
LLM-backed meeting detection + structured extraction.

- Real path: OpenAI Chat Completions with JSON object mode + Pydantic validation.
- Fallback: MOCK_LLM=true or missing OPENAI_API_KEY returns no meeting (skips extraction).
"""

from __future__ import annotations

import json
import os
from typing import Any

from openai import OpenAI

from orchestrator.prompts import MEETING_EXTRACTION_SYSTEM, build_user_prompt
from shared.schemas import MeetingExtractionResult


def _use_mock_llm() -> bool:
    flag = os.environ.get("MOCK_LLM", "").lower().strip()
    if flag in ("1", "true", "yes"):
        return True
    if not (os.environ.get("OPENAI_API_KEY") or "").strip():
        return True
    return False


def _fallback_no_llm(subject: str, body: str) -> MeetingExtractionResult:
    """When OpenAI is disabled: never extract meetings (avoids bogus calendar events)."""
    _ = (subject, body)
    return MeetingExtractionResult(contains_meeting=False, meeting=None)


def extract_meeting_from_email(*, subject: str, body: str) -> MeetingExtractionResult:
    """
    Public entry: returns validated MeetingExtractionResult.

    This function is intentionally separate from MCP — same extraction could be
    fed by IMAP, webhooks, or a CLI.
    """
    if _use_mock_llm():
        return _fallback_no_llm(subject, body)

    client = OpenAI()
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    user = build_user_prompt(subject=subject, body=body)
    resp = client.chat.completions.create(
        model=model,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": MEETING_EXTRACTION_SYSTEM},
            {"role": "user", "content": user},
        ],
    )
    raw = resp.choices[0].message.content or ""
    data: dict[str, Any] = json.loads(raw)
    return MeetingExtractionResult.model_validate(data)
