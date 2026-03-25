"""
Shared Google OAuth2 for Gmail + Calendar.

One desktop OAuth client (`credentials.json`) and one refreshable token (`token.json`)
cover both APIs — you consent once in the browser (via `scripts.google_auth_setup`),
then MCP servers can refresh silently in the background.

Required APIs in Google Cloud Console:
  - Gmail API
  - Google Calendar API

Scopes (least privilege for this project):
  - gmail.modify     — read messages, add labels, mark read
  - calendar.events — create/list events on calendars you can access
"""

from __future__ import annotations

import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

SCOPES: list[str] = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/calendar.events",
]


def credentials_path() -> Path:
    """Path to OAuth *client* JSON (Desktop client from Google Cloud Console)."""
    raw = os.environ.get("GOOGLE_CREDENTIALS_PATH", "credentials.json")
    return Path(raw).expanduser().resolve()


def token_path() -> Path:
    """Path to the saved user token (created by `python -m scripts.google_auth_setup`)."""
    raw = os.environ.get("GOOGLE_TOKEN_PATH", "token.json")
    return Path(raw).expanduser().resolve()


def get_credentials() -> Credentials:
    """
    Load and return valid credentials, refreshing if needed.

    Raises:
        FileNotFoundError: if `credentials.json` is missing.
        RuntimeError: if `token.json` is missing or cannot be refreshed — run auth setup.
    """
    cp = credentials_path()
    tp = token_path()
    if not cp.exists():
        raise FileNotFoundError(
            f"OAuth client secrets not found: {cp}\n"
            "Download a Desktop OAuth client JSON from Google Cloud Console and set "
            "GOOGLE_CREDENTIALS_PATH, or place the file as ./credentials.json."
        )

    creds: Credentials | None = None
    if tp.exists():
        creds = Credentials.from_authorized_user_file(str(tp), SCOPES)

    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        tp.parent.mkdir(parents=True, exist_ok=True)
        with open(tp, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
        return creds

    raise RuntimeError(
        f"No valid Google token at {tp}.\n"
        "Run once from the repo root (browser will open):\n"
        "  PYTHONPATH=. python -m scripts.google_auth_setup"
    )
