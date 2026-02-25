# Handoff Document

> This is the document you'd give to a new developer — or paste as context to a fresh AI session — to get them up to speed instantly.

## What This Project Does

A privacy-first meeting notes agent. You give it a meeting link (Zoom, Google Meet, or Microsoft Teams), a bot joins the meeting, listens and transcribes using local Whisper (no data leaves your infrastructure), then generates structured notes with action items/todos using an LLM, and emails the summary to all meeting attendees. Supports English and Hindi.

## How to Run It Locally

```bash
# Clone
git clone [TBD — repo URL]
cd meeting-notes-pixelandpunch

# Frontend (Next.js)
cd frontend
npm install
cp .env.example .env.local
# Fill in your keys (see below)
npm run dev

# Backend (FastAPI) — in a separate terminal
cd backend
pip install -r requirements.txt
cp .env.example .env
# Fill in your keys (see below)
uvicorn main:app --reload

# MCP Setup
# See /docs/mcp.md for MCP server configuration
```

## Key Files to Know

| File/Folder | What it does |
|-------------|-------------|
| `frontend/` | Next.js app — meeting link submission UI + notes dashboard |
| `backend/` | FastAPI server — bot orchestration, transcription, summarization |
| `backend/bot/` | Meeting bot logic for Zoom, Meet, Teams |
| `backend/transcribe/` | Whisper integration for local speech-to-text |
| `backend/summarize/` | LLM-powered note summarization and action item extraction |
| `backend/email/` | Email sending service for meeting notes distribution |
| `docs/` | All project documentation (you are here) |
| `.env` / `.env.local` | Environment variables (see below and mcp.md for MCP keys) |

> ⚠️ **Note:** File structure above is planned — actual paths may differ once scaffolded.

## Current Architecture Summary

See [docs/architecture.md](architecture.md) for the full architecture document.

**TL;DR:** Next.js frontend → FastAPI backend → meeting bots (Zoom/Meet/Teams) → local Whisper transcription → LLM summarization → email delivery. All audio processing stays local for privacy. PostgreSQL for data persistence.

## Environment Variables Required

| Variable | What it's for | Where to get it |
|----------|--------------|-----------------|
| `OPENAI_API_KEY` | LLM summarization (or use Anthropic) | [platform.openai.com](https://platform.openai.com) |
| `ZOOM_CLIENT_ID` | Zoom bot API access | [marketplace.zoom.us](https://marketplace.zoom.us) |
| `ZOOM_CLIENT_SECRET` | Zoom bot API access | Zoom Marketplace |
| `GOOGLE_MEET_CREDENTIALS` | Google Meet bot access | [console.cloud.google.com](https://console.cloud.google.com) |
| `TEAMS_APP_ID` | Teams bot access | [portal.azure.com](https://portal.azure.com) |
| `TEAMS_APP_SECRET` | Teams bot access | Azure Portal |
| `DATABASE_URL` | PostgreSQL connection string | Your database provider |
| `SMTP_HOST` | Email sending | Your email provider |
| `SMTP_USER` | Email sending | Your email provider |
| `SMTP_PASS` | Email sending | Your email provider |
| `OPENCLAW_API_KEY` | OpenClaw connector (future) | [TBD] |

## Known Issues / TODOs

- [TBD] — To be filled as development progresses
- Google Meet join flow is the hardest platform — may have reliability issues
- Hindi-English code-switching in transcription needs tuning
- Long meeting (1hr+) stability not yet tested
- OpenClaw connector is scaffolded but inactive

## MCP Servers Required

See [docs/mcp.md](mcp.md) for full details.

| Server | Purpose |
|--------|---------|
| Filesystem MCP | Read/write project files during dev |
| GitHub MCP | Repo management |
| PostgreSQL MCP | Database queries during dev/debug |
| Playwright MCP | Browser automation testing |

## Who Built This & When

- **Creator:** PixelAndPunch
- **Started:** February 2026
- **Built with:** Vibe coding methodology using Claude + VS Code + Continue
