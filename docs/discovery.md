# Discovery

> Fill this out FIRST before anything else. This is the north star document.

## One-Line Summary
<!-- What does this app do in one sentence? -->
A privacy-first AI agent that joins meetings on Zoom, Google Meet, and Microsoft Teams — listens, takes notes, summarizes, and sends structured meeting notes with action items to attendees via email.

## Problem Statement
<!-- What pain does this solve? Who has the pain? -->
Enterprise professionals attend multiple meetings daily and face a painful trade-off: either manually take notes (distracting, incomplete, time-consuming) or use third-party transcription services that send sensitive meeting data to external servers, creating unacceptable data privacy and security risks. There is no self-hosted, privacy-respecting solution that automates the full loop from joining a meeting to delivering structured notes.

## Target User
<!-- Be specific. -->
**Primary:** The creator — an enterprise professional who sits in numerous meetings every day and needs automated, confidential meeting notes without leaking data to third-party services.

**General:** Privacy-conscious professionals and teams who conduct meetings regularly and need transcription, summarization, and action-item extraction without compromising data security.

## Core Use Cases
<!-- List the 3-5 main things a user will DO with this app -->
1. Send a meeting link (Zoom, Google Meet, or Teams) → bot joins, records, and takes notes automatically
2. Receive a structured summary with specific CTAs/ToDos after the meeting ends
3. Have the bot send email to all meeting participants with the relevant meeting notes and action items
4. Connect to OpenClaw for future sub-agent task automation (connector ready, not active in v1)
5. Capture screenshots at key moments during meetings when important content is shared

## Out of Scope (for now)
<!-- What are we explicitly NOT building in this version? -->
- OpenClaw sub-agent task execution (connector will be built, but spawning sub-agents is v2+)
- Multi-language support beyond English and Hindi
- Real-time collaborative note editing during meetings
- Mobile app / native desktop app (web-first)
- Calendar integration for auto-joining scheduled meetings
- Meeting recording video playback / storage

## Success Criteria
<!-- How will we know when v1 is done and working? -->
v1 is **done** when:
- [ ] The bot can join a meeting on Zoom, Google Meet, or Teams via a shared link
- [ ] It stays connected for the full duration of long meetings (1hr+)
- [ ] It accurately transcribes and takes notes (English and Hindi)
- [ ] It generates a structured summary with categorized action items / ToDos
- [ ] It sends an email to meeting participants with the notes and todos
- [ ] The OpenClaw connector is scaffolded and ready (but not required to be active)
- [ ] All data stays within the user's own infrastructure — no third-party transcription services

## Gut-Check Questions
- [ ] Does this already exist? — Yes, but existing tools (Otter.ai, Fireflies, etc.) send data to third parties. Our angle: **privacy-first, self-hosted, with automation hooks via OpenClaw.**
- [x] Can this be built in a reasonable timeframe? — Yes, confirmed by the creator.
- [x] Is the core loop clear and simple? — User sends meeting link → bot joins → listens → takes notes → sends summary + todos via email.
