# Decision Log

> Every time we make a non-obvious choice, log it here. This prevents re-litigating decisions and helps AI assistants understand the WHY behind the codebase.

---

## Template

```
[DECISION-XXX] Title of Decision
- **Date:**
- **Status:** Decided / Revisiting / Reversed
- **Context:** What situation forced this decision?
- **Options Considered:**
  - Option A: description — pros/cons
  - Option B: description — pros/cons
- **Decision:** What we chose
- **Reasoning:** Why
- **Consequences:** What does this decision close off or open up?
```

---

## [DECISION-001] Privacy-First Transcription with Local Whisper

- **Date:** 2026-02-22
- **Status:** Decided
- **Context:** The entire motivation for this project is that existing meeting note tools send data to third-party servers. We need speech-to-text that runs locally.
- **Options Considered:**
  - Option A: OpenAI Whisper API (cloud) — Best accuracy, easy to use, but sends audio to OpenAI servers. Defeats the purpose.
  - Option B: Local Whisper / faster-whisper — Runs entirely on our infrastructure. Requires GPU. Slightly less convenient but fully private.
  - Option C: Google Cloud Speech / Azure Speech — Enterprise-grade, but still third-party cloud processing.
- **Decision:** Local Whisper (faster-whisper)
- **Reasoning:** Privacy is the core value proposition. Sending audio to any third party is a non-starter. Whisper supports English and Hindi, which are our two target languages.
- **Consequences:** Requires GPU on the server. Limits hosting options (needs a VPS with GPU, not serverless). Slightly more complex deployment. But: full data sovereignty.

---

## [DECISION-002] Python (FastAPI) for Backend

- **Date:** 2026-02-22
- **Status:** Decided
- **Context:** Need a backend that handles meeting bot orchestration, audio processing, Whisper transcription, and LLM summarization.
- **Options Considered:**
  - Option A: Node.js (Express) — Good for real-time, large ecosystem. But Python has better AI/ML libraries.
  - Option B: Python (FastAPI) — Best AI/ML ecosystem, Whisper runs natively, async support, fast.
  - Option C: Python (Django) — Full-featured but heavier than needed for an API service.
- **Decision:** Python with FastAPI
- **Reasoning:** Whisper, audio processing (FFmpeg bindings), and LLM client libraries are all Python-native. FastAPI is async, fast, and has excellent typing support.
- **Consequences:** Two-language stack (Next.js frontend in TypeScript + FastAPI backend in Python). Need to manage two runtimes. But the AI/ML ecosystem advantage is worth it.

---

## [DECISION-003] Next.js for Frontend

- **Date:** 2026-02-22
- **Status:** Decided
- **Context:** Creator specified "if it is React then please use Next.js." Need a frontend for meeting link submission and notes display.
- **Options Considered:**
  - Option A: Next.js — SSR, API routes, React-based, creator preference.
  - Option B: Plain React (Vite) — Simpler, but no SSR or built-in API routes.
  - Option C: No frontend (CLI only) — Fast to build, but poor UX for the core loop.
- **Decision:** Next.js
- **Reasoning:** Creator preference. Also provides API routes that can proxy to FastAPI, and SSR for the dashboard.
- **Consequences:** Slightly more complex frontend setup. But gives us room to grow the UI.

---

## [DECISION-004] OpenClaw Connector: Build Now, Activate Later

- **Date:** 2026-02-22
- **Status:** Decided
- **Context:** Creator wants OpenClaw integration for spawning sub-agents to execute action items — but explicitly said this is future scope.
- **Options Considered:**
  - Option A: Build and activate OpenClaw in v1 — Too much scope.
  - Option B: Build the connector/interface in v1, but don't activate it — Ready for v2 with minimal work.
  - Option C: Ignore OpenClaw entirely until v2 — Might require architectural changes later.
- **Decision:** Build the connector interface in v1, leave it inactive
- **Reasoning:** Designing the interface now ensures the architecture supports it. Activating it is a v2 task.
- **Consequences:** Small amount of extra scaffolding work in v1. But v2 OpenClaw integration becomes a plugin, not a rewrite.

---

<!-- Add new decisions above this line -->
