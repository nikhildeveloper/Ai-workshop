"""
Gmail API adapter (OAuth2 user credentials).

Requires:
  - `GOOGLE_CREDENTIALS_PATH` → Desktop OAuth client JSON from Google Cloud Console
  - `GOOGLE_TOKEN_PATH` → created by `python -m scripts.google_auth_setup`

Gmail labels are Gmail *user* labels (created on demand). `label_email` also removes
`UNREAD` when the label name starts with `processed`.
"""

from __future__ import annotations

import base64
import os
import re
from typing import Any

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from email_mcp_server.adapters.base import EmailAdapter
from shared.google_oauth import get_credentials


def _decode_b64(data: str) -> str:
    padded = data + "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(padded).decode("utf-8", errors="replace")


def _collect_plain_text(payload: dict[str, Any]) -> str:
    """Walk multipart payloads; prefer text/plain, else strip a coarse text/html."""
    mime = payload.get("mimeType", "")
    if mime == "text/plain" and payload.get("body", {}).get("data"):
        return _decode_b64(payload["body"]["data"])

    parts = payload.get("parts") or []
    text_plain = ""
    text_html = ""
    for part in parts:
        p_mime = part.get("mimeType", "")
        if p_mime.startswith("multipart/"):
            inner = _collect_plain_text(part)
            if inner.strip():
                return inner
        if p_mime == "text/plain" and part.get("body", {}).get("data"):
            text_plain = _decode_b64(part["body"]["data"])
        elif p_mime == "text/html" and part.get("body", {}).get("data"):
            text_html = _decode_b64(part["body"]["data"])

    if text_plain.strip():
        return text_plain
    if text_html.strip():
        return re.sub(r"<[^>]+>", " ", text_html)
    if payload.get("body", {}).get("data"):
        return _decode_b64(payload["body"]["data"])
    return ""


def _header_map(headers: list[dict[str, str]] | None) -> dict[str, str]:
    out: dict[str, str] = {}
    for h in headers or []:
        name = h.get("name")
        val = h.get("value")
        if name and val is not None:
            out[name.lower()] = val
    return out


class GmailAdapter(EmailAdapter):
    def __init__(self) -> None:
        creds = get_credentials()
        self._service = build("gmail", "v1", credentials=creds, cache_discovery=False)

    def list_unread(self) -> list[dict[str, Any]]:
        q = os.environ.get("GMAIL_UNREAD_QUERY", "is:unread in:inbox")
        max_n = int(os.environ.get("GMAIL_MAX_UNREAD", "25"))
        resp = (
            self._service.users()
            .messages()
            .list(userId="me", q=q, maxResults=max_n)
            .execute()
        )
        rows: list[dict[str, Any]] = []
        for m in resp.get("messages") or []:
            mid = m["id"]
            meta = (
                self._service.users()
                .messages()
                .get(
                    userId="me",
                    id=mid,
                    format="metadata",
                    metadataHeaders=["From", "Subject"],
                )
                .execute()
            )
            hm = _header_map(meta.get("payload", {}).get("headers"))
            rows.append(
                {
                    "id": mid,
                    "from": hm.get("from", ""),
                    "subject": hm.get("subject", ""),
                    "snippet": meta.get("snippet", ""),
                    "labels": list(meta.get("labelIds", [])),
                }
            )
        return rows

    def get_email(self, email_id: str) -> dict[str, Any]:
        try:
            msg = (
                self._service.users()
                .messages()
                .get(userId="me", id=email_id, format="full")
                .execute()
            )
        except HttpError as e:
            return {"error": f"gmail get failed: {e}"}

        pl = msg.get("payload", {}) or {}
        hm = _header_map(pl.get("headers"))
        body = _collect_plain_text(pl)
        unread = "UNREAD" in (msg.get("labelIds") or [])
        return {
            "id": email_id,
            "from": hm.get("from", ""),
            "subject": hm.get("subject", ""),
            "body": body,
            "labels": list(msg.get("labelIds", [])),
            "read": not unread,
        }

    def label_email(self, email_id: str, label: str) -> dict[str, Any]:
        try:
            label_id = self._get_or_create_user_label_id(label)
            body: dict[str, Any] = {"addLabelIds": [label_id]}
            if label.startswith("processed"):
                body["removeLabelIds"] = ["UNREAD"]
            self._service.users().messages().modify(userId="me", id=email_id, body=body).execute()
        except HttpError as e:
            return {"ok": False, "error": str(e)}
        return {"ok": True, "email_id": email_id, "labels": [label]}

    def _get_or_create_user_label_id(self, name: str) -> str:
        lst = self._service.users().labels().list(userId="me").execute()
        for lb in lst.get("labels", []):
            if lb.get("name") == name and lb.get("type") == "user":
                return str(lb["id"])
        created = (
            self._service.users()
            .labels()
            .create(
                userId="me",
                body={
                    "name": name,
                    "labelListVisibility": "labelShow",
                    "messageListVisibility": "show",
                },
            )
            .execute()
        )
        return str(created["id"])
