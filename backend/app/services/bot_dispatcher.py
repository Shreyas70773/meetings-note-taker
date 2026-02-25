"""
Bot Dispatcher — manages the complete bot lifecycle.

Full pipeline:
  1. Join meeting via browser (Zoom / Google Meet)
  2. Monitor the connection (poll every 15s)
  3. When meeting ends: stop audio capture
  4. Transcribe audio via OpenAI Whisper API
  5. Summarize transcript via GPT-4o
  6. Save transcript + notes to DB
  7. Send email with meeting notes
"""

import asyncio
import logging
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import async_session_factory
from app.db.models import (
    Meeting, MeetingStatus, PlatformType,
    Transcript, MeetingNotes,
)
from app.config import get_settings

logger = logging.getLogger(__name__)

_running_tasks: dict[str, asyncio.Task] = {}
_last_messages: dict[str, str] = {}


def get_last_message(meeting_id: str) -> Optional[str]:
    return _last_messages.get(meeting_id)


# ═══════════════════════════════════════════════════════════════
#  Public API
# ═══════════════════════════════════════════════════════════════

async def dispatch_bot(meeting_id: str):
    """Fire-and-forget: launch background task for the full pipeline."""
    existing = _running_tasks.get(meeting_id)
    if existing and not existing.done():
        existing.cancel()

    task = asyncio.create_task(_bot_lifecycle(meeting_id))
    _running_tasks[meeting_id] = task
    task.add_done_callback(lambda t: _running_tasks.pop(meeting_id, None))


async def cancel_bot(meeting_id: str) -> bool:
    task = _running_tasks.get(meeting_id)
    cancelled = False
    if task and not task.done():
        task.cancel()
        cancelled = True

    from app.services import zoom_service, gmeet_service
    await zoom_service.leave_meeting(meeting_id)
    await gmeet_service.leave_meeting(meeting_id)
    return cancelled


async def process_after_leave(meeting_id: str):
    """Run post-processing pipeline after a manual /bot/leave.

    Called by the bot router after cancel_bot — fires a background task
    to transcribe → summarize → email.
    """
    task = asyncio.create_task(_post_process(meeting_id))
    _running_tasks[meeting_id] = task
    task.add_done_callback(lambda t: _running_tasks.pop(meeting_id, None))


# ═══════════════════════════════════════════════════════════════
#  Full lifecycle
# ═══════════════════════════════════════════════════════════════

async def _bot_lifecycle(meeting_id: str):
    """Complete pipeline: join → monitor → transcribe → summarize → email."""
    async with async_session_factory() as db:
        try:
            result = await db.execute(
                select(Meeting).where(Meeting.id == meeting_id)
            )
            meeting = result.scalar_one_or_none()
            if not meeting:
                logger.error(f"Meeting {meeting_id} not found")
                return

            platform = meeting.platform
            link = meeting.meeting_link

            logger.info(f"Bot lifecycle started: {platform.value} -- {link}")

            # ── Phase 1: Join the meeting ──
            if platform == PlatformType.ZOOM:
                audio_path = await _handle_zoom(meeting, db)
            elif platform == PlatformType.GOOGLE_MEET:
                audio_path = await _handle_google_meet(meeting, db)
            else:
                await _update_status(meeting, db, MeetingStatus.FAILED,
                                     f"Platform {platform.value} not supported")
                return

            # If join or monitor failed, audio_path will be None
            if audio_path is None:
                logger.info(f"No audio path for {meeting_id} — skipping post-processing")
                return

            # ── Phase 2-4: Post-processing ──
            await _run_post_pipeline(meeting, db, audio_path)

        except asyncio.CancelledError:
            logger.info(f"Bot task cancelled for {meeting_id}")
            # Post-processing will be handled by process_after_leave
            raise
        except Exception as e:
            logger.error(f"Bot lifecycle error for {meeting_id}: {e}", exc_info=True)
            try:
                await _update_status(meeting, db, MeetingStatus.FAILED, str(e))
            except Exception:
                pass


async def _post_process(meeting_id: str):
    """Post-processing pipeline for manual leave — runs in background."""
    from app.services import zoom_service, gmeet_service

    async with async_session_factory() as db:
        try:
            result = await db.execute(
                select(Meeting).where(Meeting.id == meeting_id)
            )
            meeting = result.scalar_one_or_none()
            if not meeting:
                logger.error(f"Meeting {meeting_id} not found for post-processing")
                return

            # Find the audio file
            audio_path = (zoom_service.get_audio_path(meeting_id)
                          or gmeet_service.get_audio_path(meeting_id))

            if not audio_path:
                await _update_status(meeting, db, MeetingStatus.FAILED,
                                     "No audio recording found")
                return

            logger.info(f"Post-processing meeting {meeting_id}, audio: {audio_path}")
            await _run_post_pipeline(meeting, db, audio_path)

        except Exception as e:
            logger.error(f"Post-processing error for {meeting_id}: {e}", exc_info=True)
            try:
                async with async_session_factory() as db2:
                    result = await db2.execute(
                        select(Meeting).where(Meeting.id == meeting_id)
                    )
                    m = result.scalar_one_or_none()
                    if m:
                        await _update_status(m, db2, MeetingStatus.FAILED, str(e))
            except Exception:
                pass


async def _run_post_pipeline(meeting: Meeting, db: AsyncSession,
                             audio_path: str) -> None:
    """Shared pipeline: transcribe → summarize → email → complete."""
    await _transcribe(meeting, db, audio_path)
    await _summarize(meeting, db)
    await _send_email(meeting, db)
    await _update_status(meeting, db, MeetingStatus.COMPLETED,
                         "Meeting notes generated and emailed successfully!")
    logger.info(f"Pipeline complete for meeting {meeting.id}")


# ═══════════════════════════════════════════════════════════════
#  Zoom handler
# ═══════════════════════════════════════════════════════════════

async def _handle_zoom(meeting: Meeting, db: AsyncSession) -> Optional[str]:
    """Join Zoom, monitor, return audio path when done."""
    from app.services import zoom_service

    link = meeting.meeting_link

    # Optional enrichment
    try:
        info = await zoom_service.enrich_meeting_info(link)
        if info and info.get("topic") and not meeting.title:
            meeting.title = info["topic"]
            await db.commit()
    except Exception:
        pass

    logger.info(f"Joining Zoom via browser: {link}")
    result = await zoom_service.join_meeting_browser(link, meeting.id)

    if not result["success"]:
        await _update_status(meeting, db, MeetingStatus.FAILED, result["message"])
        return None

    meeting.started_at = datetime.utcnow()
    await _update_status(meeting, db, MeetingStatus.IN_PROGRESS, result["message"])

    # Monitor until meeting ends
    await _monitor(meeting, db, zoom_service)

    # Get the audio file
    audio_path = zoom_service.get_audio_path(meeting.id)
    meeting.ended_at = datetime.utcnow()
    if meeting.started_at:
        meeting.duration_minutes = int((meeting.ended_at - meeting.started_at).total_seconds() / 60)
    await db.commit()

    return audio_path


# ═══════════════════════════════════════════════════════════════
#  Google Meet handler
# ═══════════════════════════════════════════════════════════════

async def _handle_google_meet(meeting: Meeting, db: AsyncSession) -> Optional[str]:
    """Join Google Meet, monitor, return audio path when done."""
    from app.services import gmeet_service

    link = meeting.meeting_link

    code = gmeet_service.extract_meet_code(link)
    if not code:
        await _update_status(meeting, db, MeetingStatus.FAILED, "Invalid Google Meet link")
        return None

    logger.info(f"Joining Google Meet via browser: {link}")
    result = await gmeet_service.join_meeting(link, meeting.id)

    if not result["success"]:
        await _update_status(meeting, db, MeetingStatus.FAILED, result["message"])
        return None

    meeting.started_at = datetime.utcnow()
    await _update_status(meeting, db, MeetingStatus.IN_PROGRESS, result["message"])

    # Monitor until meeting ends
    await _monitor(meeting, db, gmeet_service)

    # Get the audio file
    audio_path = gmeet_service.get_audio_path(meeting.id)
    meeting.ended_at = datetime.utcnow()
    if meeting.started_at:
        meeting.duration_minutes = int((meeting.ended_at - meeting.started_at).total_seconds() / 60)
    await db.commit()

    return audio_path


# ═══════════════════════════════════════════════════════════════
#  Monitor — polls bot status until disconnect
# ═══════════════════════════════════════════════════════════════

async def _monitor(meeting: Meeting, db: AsyncSession, service) -> None:
    """Poll bot status every 15 seconds until it disconnects."""
    logger.info(f"Monitoring meeting {meeting.id}...")
    consecutive_failures = 0
    max_failures = 3  # Only disconnect after 3 consecutive failures

    while True:
        await asyncio.sleep(15)
        try:
            status = await service.get_bot_status(meeting.id)
            if not status["connected"]:
                consecutive_failures += 1
                logger.info(f"Bot disconnected check {consecutive_failures}/{max_failures} for {meeting.id}: {status['message']}")
                if consecutive_failures >= max_failures:
                    logger.info(f"Bot confirmed disconnected for meeting {meeting.id}")
                    # Leave cleanly and save audio
                    await service.leave_meeting(meeting.id)
                    break
            else:
                consecutive_failures = 0  # Reset on successful check
        except Exception as e:
            logger.warning(f"Monitor error for {meeting.id}: {e}")
            consecutive_failures += 1
            if consecutive_failures >= max_failures:
                try:
                    await service.leave_meeting(meeting.id)
                except Exception:
                    pass
                break


# ═══════════════════════════════════════════════════════════════
#  Transcribe
# ═══════════════════════════════════════════════════════════════

async def _transcribe(meeting: Meeting, db: AsyncSession, audio_path: str) -> None:
    """Transcribe audio and save to DB."""
    from app.services.transcription_service import transcription_service

    await _update_status(meeting, db, MeetingStatus.TRANSCRIBING,
                         "Transcribing meeting audio...")

    result = await transcription_service.transcribe(audio_path)

    # Save transcript to DB
    transcript = Transcript(
        meeting_id=meeting.id,
        raw_text=result["raw_text"],
        language=result["language"],
        segments=result["segments"],
    )
    db.add(transcript)
    await db.commit()

    logger.info(f"Transcript saved for meeting {meeting.id}: {len(result['raw_text'])} chars")


# ═══════════════════════════════════════════════════════════════
#  Summarize
# ═══════════════════════════════════════════════════════════════

async def _summarize(meeting: Meeting, db: AsyncSession) -> None:
    """Summarize transcript and save notes to DB."""
    from app.services.summarization_service import summarization_service

    await _update_status(meeting, db, MeetingStatus.SUMMARIZING,
                         "Generating meeting notes with AI...")

    # Load transcript from DB
    result = await db.execute(
        select(Transcript).where(Transcript.meeting_id == meeting.id)
    )
    transcript = result.scalar_one_or_none()
    if not transcript:
        logger.error(f"No transcript found for meeting {meeting.id}")
        return

    notes_data = await summarization_service.summarize(transcript.raw_text)

    # Save notes to DB
    notes = MeetingNotes(
        meeting_id=meeting.id,
        summary=notes_data["summary"],
        action_items=notes_data["action_items"],
        key_points=notes_data["key_points"],
    )
    db.add(notes)
    await db.commit()

    logger.info(f"Meeting notes saved for {meeting.id}")


# ═══════════════════════════════════════════════════════════════
#  Email
# ═══════════════════════════════════════════════════════════════

async def _send_email(meeting: Meeting, db: AsyncSession) -> None:
    """Send meeting notes via email."""
    from app.services.email_service import email_service

    settings = get_settings()
    if not settings.smtp_user:
        logger.warning("No SMTP user configured — skipping email")
        return

    # Load notes and transcript
    result = await db.execute(
        select(MeetingNotes).where(MeetingNotes.meeting_id == meeting.id)
    )
    notes = result.scalar_one_or_none()
    if not notes:
        logger.error(f"No notes found for meeting {meeting.id}")
        return

    result = await db.execute(
        select(Transcript).where(Transcript.meeting_id == meeting.id)
    )
    transcript = result.scalar_one_or_none()
    transcript_text = transcript.raw_text if transcript else ""

    # Build subject
    title = meeting.title or "Meeting"
    subject = f"Meeting Notes: {title}"

    # Send to the configured email (self)
    to_email = settings.smtp_user
    success = await email_service.send_meeting_notes(
        to_email=to_email,
        subject=subject,
        summary=notes.summary,
        action_items=notes.action_items or [],
        key_points=notes.key_points or [],
        transcript_text=transcript_text,
    )

    if success:
        _last_messages[meeting.id] = f"Meeting notes emailed to {to_email}"
        logger.info(f"Meeting notes emailed to {to_email}")
    else:
        logger.warning(f"Failed to email meeting notes to {to_email}")


# ═══════════════════════════════════════════════════════════════
#  Shared helper
# ═══════════════════════════════════════════════════════════════

async def _update_status(meeting: Meeting, db: AsyncSession,
                         status: MeetingStatus, message: str = ""):
    meeting.status = status
    await db.commit()
    await db.refresh(meeting)
    _last_messages[meeting.id] = message
    logger.info(f"Meeting {meeting.id} status -> {status.value}: {message}")
