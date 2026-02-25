# Build Plan

> Fill this out FOURTH. This is the ordered list of what to build and in what sequence.

## Phases

### Phase 0: Foundation
- [ ] Repo setup (Git init, .gitignore, README)
- [ ] Environment variables / secrets (.env.example)
- [ ] MCP servers configured and tested (filesystem at minimum)
- [ ] Next.js frontend scaffold
- [ ] FastAPI backend scaffold
- [ ] Database setup (PostgreSQL — local dev instance)
- [ ] Project folder structure established
- [ ] Basic health check endpoints working (frontend + backend)

### Phase 1: Core Loop (MVP)
<!-- The minimum set of features that proves the idea works -->
- [ ] Bot joins a Zoom meeting via link
- [ ] Audio capture from the meeting
- [ ] Whisper transcription (local, English + Hindi)
- [ ] Raw transcript stored in database
- [ ] LLM summarization of transcript → structured notes + action items
- [ ] Meeting notes displayed in frontend
- [ ] Basic meeting submission UI (paste a link, see results)

### Phase 2: Make It Real
<!-- What turns the MVP into something you'd actually use -->
- [ ] Google Meet bot join support
- [ ] Microsoft Teams bot join support
- [ ] Attendee extraction from meeting platform
- [ ] Email sending — meeting notes + todos to all attendees
- [ ] Screenshot capture at key moments
- [ ] Meeting history / dashboard view
- [ ] OpenClaw connector scaffolded (ready but not active)
- [ ] Hindi-English code-switching handling improvements

### Phase 3: Polish & Deploy
- [ ] Error handling and retry logic (bot disconnects, API failures)
- [ ] Auth (if needed — [TBD] based on single-user vs multi-user)
- [ ] Long meeting stability testing (1hr+ meetings)
- [ ] Deployment to hosting environment
- [ ] Email templates (professional formatting)
- [ ] README with setup instructions
- [ ] Handoff document completed

---

## Vibe Coding Session Structure
<!-- How to run each build session effectively -->

Each session should:

1. **Start** by reading `progress.md` — know where we left off
2. **Pick ONE item** from the plan above
3. **Write the prompt** (save it to `prompts.md` if it's good)
4. **Build → test → commit**
5. **Update `progress.md`** before stopping
6. **Log any decisions** made in `decisions.md`

### Session Time Estimate
- Phase 0: 1–2 sessions
- Phase 1: 3–5 sessions
- Phase 2: 4–6 sessions
- Phase 3: 2–3 sessions

### First Session Goal
Project scaffold + MCP config working. Next.js frontend shell + FastAPI backend shell both running with health checks passing.
