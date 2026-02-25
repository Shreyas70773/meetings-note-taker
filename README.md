# 🎙️ Meeting Notes AI Agent

An AI-powered meeting assistant that joins your Zoom meetings, records audio, transcribes it using Whisper, generates structured notes with action items, and emails the summary — all self-hosted for privacy.

## ✨ Features

- **🤖 Automated Bot Join** — Paste a Zoom link, bot joins via browser automatically
- **🎧 Audio Capture** — Records meeting audio at 48kHz/128kbps for high quality
- **📝 High-Quality Transcription** — Uses faster-whisper locally with VAD filtering, audio normalization, and hallucination cleanup
- **🧠 AI Summarization** — GPT-4o generates structured notes with key points and action items
- **📧 Auto Email** — Meeting notes emailed automatically when the meeting ends
- **🔒 Privacy-First** — Audio stays on your machine; transcription runs locally

## 🏗️ Architecture

```
[Next.js Frontend] → Paste meeting link
        ↓
[FastAPI Backend] → Dispatches bot
        ↓
[Playwright Browser Bot] → Joins Zoom, captures audio
        ↓
[Audio Preprocessing] → ffmpeg: normalize, 16kHz WAV, noise filter
        ↓
[faster-whisper] → Local transcription (medium/large-v3 model)
        ↓
[GPT-4o] → Structured meeting notes + action items
        ↓
[SMTP Email] → Send notes to you
```

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 15, React 19, TypeScript, Tailwind CSS 4 |
| Backend | Python, FastAPI |
| Database | PostgreSQL (prod) / SQLite (dev) |
| Transcription | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) (CTranslate2) |
| Summarization | OpenAI GPT-4o |
| Bot | Playwright (headless Chromium) |
| Email | SMTP (Gmail, etc.) |

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+**
- **Node.js 20+**
- **ffmpeg** — Required for audio preprocessing ([download](https://ffmpeg.org/download.html))
- **GPU (optional)** — NVIDIA GPU with CUDA for faster transcription (CPU works fine)

### 1. Clone the repo

```bash
git clone https://github.com/Shreyas70773/meetings-note-taker.git
cd meetings-note-taker
```

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate it
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

Create a `.env` file in the `backend/` folder:

```env
# App
APP_ENV=development
APP_PORT=8000

# Database (SQLite for dev, PostgreSQL for prod)
DATABASE_URL=sqlite+aiosqlite:///./meeting_notes.db

# OpenAI (required for summarization, optional fallback for transcription)
OPENAI_API_KEY=sk-your-key-here

# Whisper model (tiny|base|small|medium|large-v2|large-v3)
# 'medium' is recommended — best balance of speed and accuracy
# 'large-v3' for maximum accuracy (slower, needs more RAM)
WHISPER_MODEL_SIZE=medium

# Email (for sending meeting notes)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASS=your-app-password
EMAIL_FROM=your-email@gmail.com

# Zoom API (optional — for meeting title enrichment)
ZOOM_CLIENT_ID=
ZOOM_CLIENT_SECRET=
ZOOM_ACCOUNT_ID=
```

Start the backend:

```bash
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### 4. Open in browser

- **Frontend:** http://localhost:3000
- **API Docs:** http://localhost:8000/docs

## 📖 How It Works

1. **Submit a meeting link** on the web UI
2. **Bot joins the Zoom meeting** via Playwright browser automation
3. **Audio is captured** in real-time from the browser tab (48kHz, opus codec)
4. **When the meeting ends** (or you click "Leave"):
   - Audio is preprocessed with ffmpeg (normalize, denoise, 16kHz WAV)
   - Transcribed locally using faster-whisper with VAD filtering
   - GPT-4o generates structured notes with summary, key points, and action items
   - Notes are emailed to you automatically

## 🎯 Transcription Quality

The transcription pipeline is optimized for meeting audio:

| Feature | Description |
|---------|-------------|
| **Audio Preprocessing** | ffmpeg converts to 16kHz mono WAV, applies EBU R128 loudness normalization, 80Hz high-pass filter |
| **VAD Filtering** | Silero VAD skips silence, focuses on speech segments |
| **Beam Search** | `beam_size=5` with temperature fallback for difficult segments |
| **Hallucination Cleanup** | Removes repeated phrases and common Whisper artifacts ("Thanks for watching", etc.) |
| **Prompt Hints** | Context prompt tells Whisper this is meeting audio for better accuracy |
| **Model Selection** | `medium` model by default — use `large-v3` for best quality |

### Whisper Model Comparison

| Model | Size | Speed | Accuracy | RAM |
|-------|------|-------|----------|-----|
| `tiny` | 39MB | Fastest | Low | ~1GB |
| `base` | 74MB | Fast | Okay | ~1GB |
| `small` | 244MB | Medium | Good | ~2GB |
| **`medium`** | **769MB** | **Good** | **Great** | **~5GB** |
| `large-v3` | 1.5GB | Slow | Best | ~10GB |

## 📁 Project Structure

```
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry point
│   │   ├── config.py            # Environment config (Pydantic)
│   │   ├── schemas.py           # API request/response models
│   │   ├── db/
│   │   │   ├── database.py      # SQLAlchemy async engine
│   │   │   └── models.py        # ORM models
│   │   ├── routers/
│   │   │   ├── meetings.py      # CRUD endpoints
│   │   │   ├── bot.py           # Bot join/leave/status
│   │   │   ├── transcribe.py    # Transcription endpoint
│   │   │   ├── summarize.py     # Summarization endpoint
│   │   │   └── email.py         # Email endpoint
│   │   └── services/
│   │       ├── transcription_service.py  # Whisper pipeline
│   │       ├── summarization_service.py  # GPT-4o notes
│   │       ├── bot_dispatcher.py         # Bot lifecycle
│   │       ├── zoom_service.py           # Zoom browser bot
│   │       └── email_service.py          # SMTP sender
│   ├── recordings/              # Audio files (gitignored)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/                 # Next.js pages
│   │   ├── components/          # React components
│   │   └── lib/api.ts           # Backend API client
│   └── package.json
├── docs/                        # Project documentation
└── docker-compose.yml           # PostgreSQL for production
```

## 🔧 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/meetings` | Create a new meeting |
| `GET` | `/api/meetings` | List all meetings |
| `GET` | `/api/meetings/{id}` | Get meeting details |
| `POST` | `/api/bot/join` | Send bot to join a meeting |
| `POST` | `/api/bot/leave` | Tell bot to leave and start processing |
| `GET` | `/api/bot/status/{id}` | Check bot status |
| `POST` | `/api/transcribe/{id}` | Trigger/upload transcription |
| `POST` | `/api/summarize/{id}` | Generate meeting notes |
| `POST` | `/api/email/{id}` | Email meeting notes |
| `GET` | `/health` | Health check |

Full interactive docs at http://localhost:8000/docs

## 🐳 Database (PostgreSQL)

For production, use PostgreSQL:

```bash
docker compose up -d
```

Then set in your `.env`:
```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/meeting_notes
```

## 📝 Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | Yes | — | For summarization + transcription fallback |
| `WHISPER_MODEL_SIZE` | No | `medium` | Whisper model size |
| `SMTP_USER` | No | — | Email address for sending notes |
| `SMTP_PASS` | No | — | SMTP password / app password |
| `SMTP_HOST` | No | `smtp.gmail.com` | SMTP server |
| `ZOOM_CLIENT_ID` | No | — | Zoom API for meeting enrichment |
| `DATABASE_URL` | No | SQLite | Database connection string |

## 📄 License

Private — All rights reserved.
