"""Transcription router — Whisper-based speech-to-text."""

import os
import tempfile

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.db.models import Meeting, Transcript, MeetingStatus
from app.schemas import TranscriptResponse
from app.services.transcription_service import transcription_service

router = APIRouter()


@router.post("/{meeting_id}", response_model=TranscriptResponse)
async def transcribe_meeting(
    meeting_id: str,
    audio_file: UploadFile = File(None),
    db: AsyncSession = Depends(get_db),
):
    """Process audio → transcript using local Whisper or OpenAI API.

    1. Accept audio file upload or use the recorded file from bot
    2. Preprocess audio (normalize, convert to 16kHz WAV)
    3. Transcribe with faster-whisper (local) or OpenAI Whisper API
    4. Store timestamped transcript in database
    5. Update meeting status
    """
    result = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    meeting.status = MeetingStatus.TRANSCRIBING
    await db.flush()

    # Determine audio source
    audio_path = None
    tmp_path = None

    if audio_file:
        # Save uploaded file to temp location
        suffix = os.path.splitext(audio_file.filename or "audio.webm")[1]
        tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
        tmp_path = tmp.name
        content = await audio_file.read()
        tmp.write(content)
        tmp.close()
        audio_path = tmp_path
    else:
        # Try to find the recorded file from bot session
        from app.services import zoom_service
        audio_path = zoom_service.get_audio_path(meeting_id)

    if not audio_path or not os.path.exists(audio_path):
        raise HTTPException(
            status_code=400,
            detail="No audio file provided and no recording found for this meeting",
        )

    try:
        # Run transcription pipeline
        tx_result = await transcription_service.transcribe(audio_path)

        # Check for existing transcript and update or create
        existing = await db.execute(
            select(Transcript).where(Transcript.meeting_id == meeting_id)
        )
        transcript = existing.scalar_one_or_none()

        if transcript:
            transcript.raw_text = tx_result["raw_text"]
            transcript.language = tx_result["language"]
            transcript.segments = tx_result["segments"]
        else:
            transcript = Transcript(
                meeting_id=meeting_id,
                raw_text=tx_result["raw_text"],
                language=tx_result["language"],
                segments=tx_result["segments"],
            )
            db.add(transcript)

        await db.flush()
        await db.refresh(transcript)
        return transcript

    finally:
        # Clean up temp file if we created one
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except Exception:
                pass
