"""
FastAPI application entrypoint.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db.database import engine, Base
from app.routers import bot, transcribe, summarize, email, meetings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    settings = get_settings()
    print(f"🚀 Starting Meeting Notes Agent ({settings.app_env})")
    print(f"📦 Whisper model: {settings.whisper_model_size}")

    # Create database tables (dev only — use Alembic migrations in prod)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print("✅ Database tables ready")
    except Exception as e:
        print(f"⚠️  Database not available — running without DB: {e}")
        print("   Start PostgreSQL and restart to enable full functionality.")

    yield

    # Shutdown
    try:
        await engine.dispose()
    except Exception:
        pass
    print("👋 Meeting Notes Agent shutting down")


app = FastAPI(
    title="Meeting Notes Agent",
    description="Privacy-first meeting intelligence — transcribe, summarize, and share meeting notes.",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS — allow Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(meetings.router, prefix="/api/meetings", tags=["meetings"])
app.include_router(bot.router, prefix="/api/bot", tags=["bot"])
app.include_router(transcribe.router, prefix="/api/transcribe", tags=["transcription"])
app.include_router(summarize.router, prefix="/api/summarize", tags=["summarization"])
app.include_router(email.router, prefix="/api/email", tags=["email"])


@app.get("/health", tags=["system"])
async def health_check():
    """Health check endpoint."""
    settings = get_settings()
    return {
        "status": "healthy",
        "service": "meeting-notes-agent",
        "environment": settings.app_env,
        "version": "0.1.0",
    }
