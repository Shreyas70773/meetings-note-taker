"""
Bot router — controls meeting bot join/leave/status.

Dispatches platform-specific bots via the bot_dispatcher service.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.db.models import Meeting, MeetingStatus
from app.schemas import BotJoinRequest, BotStatusResponse
from app.services.bot_dispatcher import dispatch_bot, cancel_bot, get_last_message, process_after_leave

router = APIRouter()


@router.post("/join", response_model=BotStatusResponse)
async def bot_join(body: BotJoinRequest, db: AsyncSession = Depends(get_db)):
    """Command the bot to join a meeting.

    1. Validates the meeting exists and is in a joinable state
    2. Sets status to JOINING
    3. Dispatches a background task for the platform-specific bot
    """
    result = await db.execute(select(Meeting).where(Meeting.id == body.meeting_id))
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    if meeting.status not in (MeetingStatus.PENDING, MeetingStatus.FAILED):
        raise HTTPException(
            status_code=400,
            detail=f"Meeting is already {meeting.status.value}. Cannot join again.",
        )

    # Mark as JOINING immediately
    meeting.status = MeetingStatus.JOINING
    await db.flush()
    await db.refresh(meeting)

    # Dispatch the bot in the background — non-blocking
    await dispatch_bot(meeting.id)

    return BotStatusResponse(
        meeting_id=meeting.id,
        status=meeting.status,
        platform=meeting.platform,
        message=f"Bot dispatched for {meeting.platform.value} meeting.",
    )


@router.post("/leave", response_model=BotStatusResponse)
async def bot_leave(body: BotJoinRequest, db: AsyncSession = Depends(get_db)):
    """Command the bot to leave a meeting."""
    result = await db.execute(select(Meeting).where(Meeting.id == body.meeting_id))
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    # Cancel the background bot task + leave the meeting
    cancelled = await cancel_bot(meeting.id)

    meeting.status = MeetingStatus.TRANSCRIBING
    await db.flush()
    await db.refresh(meeting)

    # Trigger post-processing pipeline (transcribe → summarize → email)
    await process_after_leave(meeting.id)

    return BotStatusResponse(
        meeting_id=meeting.id,
        status=meeting.status,
        platform=meeting.platform,
        message="Bot leaving. Transcription phase starting." if cancelled
                else "No active bot found, but status updated.",
    )


@router.get("/status/{meeting_id}", response_model=BotStatusResponse)
async def bot_status(meeting_id: str, db: AsyncSession = Depends(get_db)):
    """Get the current bot status for a meeting."""
    result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    # Build a context-aware message — prefer the real message from the dispatcher
    real_msg = get_last_message(meeting_id)

    status_messages = {
        MeetingStatus.PENDING: "Waiting for bot dispatch.",
        MeetingStatus.JOINING: "Bot is connecting to the meeting...",
        MeetingStatus.IN_PROGRESS: "Bot is in the meeting and recording.",
        MeetingStatus.TRANSCRIBING: "Meeting ended. Transcribing audio...",
        MeetingStatus.SUMMARIZING: "Generating meeting notes...",
        MeetingStatus.COMPLETED: "Meeting notes are ready.",
        MeetingStatus.FAILED: "Bot failed to join. Check logs for details.",
    }

    return BotStatusResponse(
        meeting_id=meeting.id,
        status=meeting.status,
        platform=meeting.platform,
        message=real_msg or status_messages.get(meeting.status, "Unknown status"),
    )
