# Architecture

> Fill this out THIRD, after discovery and research are solid.

## Tech Stack
<!-- Be decisive. Pick and commit. -->

| Layer | Choice | Reason |
|-------|--------|--------|
| Frontend | Next.js (React) | Creator preference; SSR + API routes in one framework |
| Backend | Python (FastAPI) | Best ecosystem for AI/ML, Whisper integration, audio processing |
| Database | [TBD] — PostgreSQL likely | Need to persist meeting records, notes, user data, attendee info |
| Auth | [TBD] | Decide based on whether this is single-user or multi-user in v1 |
| Hosting | [TBD] | Needs GPU for Whisper; Railway / VPS / self-hosted likely |
| AI/LLM | Whisper (transcription) + OpenAI/Anthropic API (summarization) | Whisper runs locally for privacy; LLM API for smart summarization |
| Email | Nodemailer / Resend / SMTP | Sending meeting notes to participants |

## System Diagram
<!-- ASCII diagram or description of how the parts connect -->

```
[User] → [Next.js Frontend] → Sends meeting link
                ↓
        [FastAPI Backend]
                ↓
    ┌───────────┼───────────────┐
    ↓           ↓               ↓
[Zoom Bot]  [Meet Bot]   [Teams Bot]
    ↓           ↓               ↓
    └───────────┼───────────────┘
                ↓
        [Audio Capture]
                ↓
        [Whisper STT] ← (runs locally, privacy-first)
                ↓
        [Raw Transcript]
                ↓
        [LLM Summarizer] → Structured Notes + CTAs/ToDos
                ↓
        ┌───────┼───────┐
        ↓               ↓
   [Database]    [Email Service]
   (Store notes)  (Send to attendees)
                        ↓
                [OpenClaw Connector] ← (ready but inactive in v1)
```

## Data Models
<!-- Key entities and their fields -->

### Entity: Meeting
- id: UUID — unique meeting identifier
- platform: enum (zoom | google_meet | teams) — which platform
- meeting_link: string — the original meeting link
- title: string — meeting title (extracted or user-provided)
- started_at: datetime — when the bot joined
- ended_at: datetime — when the meeting ended
- duration_minutes: int — total meeting duration
- status: enum (pending | in_progress | completed | failed)
- created_at: datetime

### Entity: Transcript
- id: UUID
- meeting_id: FK → Meeting
- raw_text: text — full raw transcription
- language: string — detected language(s)
- segments: JSON — timestamped transcript segments
- created_at: datetime

### Entity: MeetingNotes
- id: UUID
- meeting_id: FK → Meeting
- summary: text — LLM-generated summary
- action_items: JSON — structured list of CTAs/ToDos with assignees
- key_points: JSON — bullet points of key discussion items
- screenshots: JSON — references to captured screenshots (if any)
- created_at: datetime

### Entity: Attendee
- id: UUID
- meeting_id: FK → Meeting
- name: string — participant name
- email: string — participant email (for sending notes)
- role: string — (optional) organizer, participant, etc.

### Entity: EmailLog
- id: UUID
- meeting_id: FK → Meeting
- attendee_id: FK → Attendee
- sent_at: datetime
- status: enum (pending | sent | failed)
- subject: string
- body_preview: text

## API Surface
<!-- Main endpoints or functions -->

### Frontend API (Next.js API Routes)
- `POST /api/meetings` — Submit a meeting link for the bot to join
- `GET /api/meetings` — List all meetings
- `GET /api/meetings/:id` — Get meeting details + notes
- `GET /api/meetings/:id/transcript` — Get full transcript
- `GET /api/meetings/:id/notes` — Get structured notes + action items
- `POST /api/meetings/:id/send-emails` — Trigger email send to attendees

### Backend API (FastAPI)
- `POST /bot/join` — Command bot to join a meeting
- `POST /bot/leave` — Command bot to leave a meeting
- `GET /bot/status/:meeting_id` — Get bot status for a meeting
- `POST /transcribe` — Process audio → transcript (Whisper)
- `POST /summarize` — Process transcript → structured notes (LLM)
- `POST /email/send` — Send meeting notes email
- `GET /health` — Health check

## Key Constraints & Assumptions
<!-- What are we assuming to be true? What are the hard limits? -->

- **Privacy is non-negotiable:** Transcription MUST run locally (Whisper). No audio sent to third-party APIs.
- **Language support:** English and Hindi only. Code-switching between the two must be handled.
- **Meeting duration:** Must support meetings of 1+ hours without dropping connection.
- **GPU required:** Whisper (especially for real-time or near-real-time) needs GPU access on the server.
- **LLM for summarization:** Summarization may use external LLM API (OpenAI/Anthropic) — this is acceptable because only the text transcript is sent, not raw audio.
- **Email:** Assumes we can get attendee email addresses (from meeting platform API or user input).

## What Could Go Wrong
<!-- Top 3 risks in the architecture -->
1. **Meeting platform bot reliability:** Zoom, Meet, and Teams each have different APIs and limitations. Maintaining bots for all three is complex. Google Meet is especially hard to join programmatically.
2. **Audio quality → transcription accuracy:** Poor audio, multiple speakers, background noise, and Hindi-English code-switching can degrade Whisper accuracy significantly.
3. **Long meeting stability:** Maintaining a persistent bot connection for 1+ hour meetings without crashes or audio drops is a non-trivial infrastructure challenge.
