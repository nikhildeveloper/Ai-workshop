# MCP + LLM lab: Gmail → meeting extraction → Google Calendar

Python orchestration over **MCP stdio** connects **Gmail**, an **LLM** (OpenAI), and **Google Calendar** with OAuth.

## What each piece does

| Piece | Role |
|--------|------|
| **MCP server** | Process speaking [MCP](https://modelcontextprotocol.io/) over stdio; exposes **tools**. Here: `email_mcp_server`, `calendar_mcp_server`. |
| **MCP tool** | Callable action (`list_unread_emails`, `create_event`, …). The **orchestrator** calls these — not the model directly. |
| **Orchestrator** | `orchestrator/main.py`: MCP clients, loop, duplicate check, calls LLM, calendar, labels. |
| **LLM** | Classifies email + returns strict JSON (`shared/schemas.py`). Disabled when `MOCK_LLM=true` or no API key (then **no** meetings are extracted). |

## End-to-end flow

1. **Email** — Unread Gmail per `GMAIL_UNREAD_QUERY` (default `is:unread in:inbox`).
2. **Email MCP** — `list_unread_emails` → `get_email`.
3. **LLM** — `extract_meeting_from_email` (if OpenAI enabled).
4. **Calendar MCP** — `list_events`, maybe `create_event`.
5. **Gmail** — `label_email` (`processed-meetings`, `processed-no-meeting`, etc.); user labels created as needed; `UNREAD` removed for `processed*` labels.

## Layout

```
Scheduler/
├── email_mcp_server/
│   ├── adapters/       # Gmail API
│   ├── server.py
│   └── store.py
├── calendar_mcp_server/
│   ├── adapters/       # Google Calendar API
│   ├── server.py
│   └── store.py
├── orchestrator/
├── scripts/google_auth_setup.py
├── shared/             # schemas.py, google_oauth.py
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

```bash
cd /path/to/Aneesh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env: OPENAI_API_KEY, GOOGLE_CALENDAR_TIMEZONE, paths to OAuth files
```

### Google OAuth (one-time)

1. [Google Cloud Console](https://console.cloud.google.com/): enable **Gmail API** + **Google Calendar API**.
2. **OAuth consent screen** — add scopes from `shared/google_oauth.py`; add yourself as **Test user** if app is in Testing.
3. **Credentials** → **Desktop** OAuth client → download as `credentials.json` (repo root or `GOOGLE_CREDENTIALS_PATH`).
4. Run: `PYTHONPATH=. python -m scripts.google_auth_setup` → creates `token.json`.

### LLM

- Set `OPENAI_API_KEY` and `MOCK_LLM=false` for real extraction.
- `MOCK_LLM=true` (or empty key): every message is treated as non-meeting → labeled `processed-no-meeting`, **no** calendar writes from extraction.

## Run

```bash
PYTHONPATH=. python -m orchestrator.main
```

### Sample extraction (illustrative JSON)

```json
{
  "contains_meeting": true,
  "meeting": {
    "title": "Design review",
    "date": "2025-03-27",
    "start_time": "14:00",
    "end_time": "15:00",
    "location": "https://meet.example.com/x",
    "description": null
  }
}
```

Prompt text lives in `orchestrator/prompts.py`.

## Environment reference

| Variable | Purpose |
|----------|---------|
| `GOOGLE_CREDENTIALS_PATH` | Desktop OAuth client JSON |
| `GOOGLE_TOKEN_PATH` | Saved user token (from auth setup) |
| `GOOGLE_CALENDAR_TIMEZONE` | IANA zone for naive LLM times |
| `GOOGLE_CALENDAR_ID` | Default `primary` |
| `GMAIL_UNREAD_QUERY` / `GMAIL_MAX_UNREAD` | Gmail list filters |
| `GOOGLE_CALENDAR_SEND_UPDATES` | `none` / `all` / `externalOnly` for `events.insert` |

If OAuth breaks after scope changes, delete `token.json` and re-run `google_auth_setup`.

## Dependencies

- `mcp[cli]`, `openai`, `pydantic`, `python-dotenv`
- `google-api-python-client`, `google-auth-oauthlib`, `google-auth-httplib2`
