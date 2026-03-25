"""
One-time (or re-consent) Google OAuth setup.

Prerequisites:
  - Gmail API + Google Calendar API enabled in Google Cloud Console
  - OAuth consent screen configured with scopes for gmail.modify + calendar.events
  - OAuth **Desktop** client → download JSON → path in GOOGLE_CREDENTIALS_PATH or ./credentials.json

Run from repo root:

  PYTHONPATH=. python -m scripts.google_auth_setup

This writes GOOGLE_TOKEN_PATH (default ./token.json). MCP servers and adapters read it.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google_auth_oauthlib.flow import InstalledAppFlow

# Repo root on path
_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

load_dotenv(_ROOT / ".env")

from shared.google_oauth import SCOPES, credentials_path, token_path  # noqa: E402


def main() -> None:
    cp = credentials_path()
    tp = token_path()
    if not cp.exists():
        raise SystemExit(f"Missing client secrets file: {cp}")

    flow = InstalledAppFlow.from_client_secrets_file(str(cp), SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent")
    tp.parent.mkdir(parents=True, exist_ok=True)
    with open(tp, "w", encoding="utf-8") as f:
        f.write(creds.to_json())
    print(f"Saved token to {tp}")


if __name__ == "__main__":
    main()
