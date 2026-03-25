"""
Pydantic models for strict meeting extraction JSON.

The LLM is instructed to output JSON matching MeetingExtractionResult. The
orchestrator validates parsed JSON with these models before calling Calendar MCP.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class MeetingDetails(BaseModel):
    """Structured meeting fields extracted from an email body."""

    title: str = Field(..., description="Short meeting title or subject line.")
    date: str = Field(
        ...,
        description="Meeting date in ISO-8601 date form YYYY-MM-DD.",
        pattern=r"^\d{4}-\d{2}-\d{2}$",
    )
    start_time: str = Field(
        ...,
        description="Start time local to the email context, HH:MM 24-hour.",
        pattern=r"^\d{2}:\d{2}$",
    )
    end_time: str = Field(
        ...,
        description="End time local to the email context, HH:MM 24-hour.",
        pattern=r"^\d{2}:\d{2}$",
    )
    location: str | None = Field(
        default=None,
        description="Physical address, video link, or room name; null if unknown.",
    )
    description: str | None = Field(
        default=None,
        description="Agenda, notes, or extra context; null if none.",
    )


class MeetingExtractionResult(BaseModel):
    """
    Root object the LLM must return.

    When contains_meeting is false, meeting should be null.
    """

    contains_meeting: bool = Field(
        ...,
        description="True only if the email proposes or confirms a scheduled meeting.",
    )
    meeting: MeetingDetails | None = Field(
        default=None,
        description="Populated when contains_meeting is true.",
    )


def extraction_json_schema() -> dict:
    """JSON Schema for tools / docs (mirrors the Pydantic models)."""
    return MeetingExtractionResult.model_json_schema()
